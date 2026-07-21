from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import Optional

from task_monitor.artifacts import collect_artifacts
from task_monitor.chain import start_chained_monitor
from task_monitor.config_loader import AppConfig, JobConfig, job_state_path
from task_monitor.detector import DetectionResult, detect_status
from task_monitor.executor import execute_on_success_step
from task_monitor.issues import scan_log_issues
from task_monitor.notifier import NotifyMessage, send_feishu_markdown
from task_monitor.notify_templates import load_notify_template, render_chain_message
from task_monitor.profiles import resolve_profile
from task_monitor.reporter import build_final_report, build_progress_report, progress_hash
from task_monitor.state import MonitorState, load_state, save_state, utc_now_iso

logger = logging.getLogger(__name__)


class TaskMonitor:
    def __init__(
        self,
        app: AppConfig,
        job: JobConfig,
        job_config_path: Path,
        dry_run_notify: bool = False,
        use_llm: bool = True,
        run_once: bool = False,
    ) -> None:
        self.app = app
        self.job = job
        self.job_config_path = job_config_path
        self.state_path = job_state_path(job_config_path)
        self.dry_run_notify = dry_run_notify
        self.use_llm = use_llm
        self.run_once = run_once
        self.profile = resolve_profile(job)
        self.webhook_url = job.webhook_url or app.webhook_url
        self.notify_template = self._load_notify_template()

    def _load_notify_template(self):
        template_name = self.profile.notify_template
        if not template_name:
            return None
        try:
            return load_notify_template(template_name)
        except FileNotFoundError:
            logger.warning("Notify template not found: %s", template_name)
            return None

    def _send(self, message: NotifyMessage) -> bool:
        return send_feishu_markdown(
            self.webhook_url, message, dry_run=self.dry_run_notify
        )

    def _chain_message(self, section: str, context: dict) -> NotifyMessage:
        if self.notify_template is not None:
            return render_chain_message(self.notify_template, section, context)
        title_map = {
            "chain_success": f"【任务接力】{context.get('parent')} → {context.get('child')}",
            "chain_failed": f"【任务接力失败】{context.get('parent')} — {context.get('step_label')}",
            "chain_manifest_missing": f"【任务接力】{context.get('parent')} — {context.get('step_label')}",
            "chain_monitor_failed": f"【任务接力失败】{context.get('parent')} — {context.get('step_label')}",
            "chain_complete": f"【任务接力完成】{context.get('parent')}",
        }
        body_map = {
            "chain_success": (
                f"步骤: {context.get('step_label')}{context.get('remaining_note', '')}\n"
                f"日志: {context.get('log_path')}\n"
                f"配置: {context.get('config_path')}"
            ),
            "chain_failed": (
                f"退出码: {context.get('exit_code')}\n{context.get('error_excerpt', '')}"
            ),
            "chain_manifest_missing": "命令已执行，但未解析到 TASK_MONITOR_CHAIN，未启动下游监控。",
            "chain_monitor_failed": f"下游 monitor 启动失败: {context.get('error', '')}",
            "chain_complete": f"已逐步执行: {context.get('step_names', '')}",
        }
        color = "red" if "failed" in section or section == "chain_manifest_missing" else "wathet"
        return NotifyMessage(
            title=title_map.get(section, "通知"),
            markdown=body_map.get(section, ""),
            header_color=color,
        )

    def _load_or_create_state(self) -> MonitorState:
        state = load_state(self.state_path)
        if state is None:
            state = MonitorState(job_name=self.job.name, started_at=utc_now_iso())
            save_state(self.state_path, state)
        return state

    def poll_once(self, state: MonitorState) -> MonitorState:
        detection = detect_status(self.job.log_path, self.job.pid_path, self.profile)
        issues = scan_log_issues(self.job.log_path, self.profile)
        artifacts = collect_artifacts(self.job, self.profile)

        new_lines = max(0, detection.log_line_count - state.last_log_line_count)
        state.poll_count += 1
        state.last_poll_at = utc_now_iso()
        state.last_log_line_count = detection.log_line_count

        if detection.status == "running":
            if self.job.notify_each_poll:
                report = build_progress_report(
                    self.app.llm,
                    self.job.name,
                    str(self.job.log_path),
                    detection,
                    issues,
                    artifacts,
                    state.poll_count,
                    new_lines,
                    use_llm=self.use_llm,
                    template=self.notify_template,
                )
                ok = self._send(report)
                if ok:
                    state.last_progress_hash = progress_hash(report)
            save_state(self.state_path, state)
            return state

        if state.notified:
            logger.info("Terminal state already notified: %s", state.terminal_status)
            return state

        append_text = None
        if detection.status == "failed" and self.job.on_success_steps:
            append_text = "失败任务已跳过下一步接力。"

        report = build_final_report(
            self.app.llm,
            self.job.name,
            str(self.job.log_path),
            detection,
            issues,
            artifacts,
            use_llm=self.use_llm,
            template=self.notify_template,
            append_text=append_text,
        )
        ok = self._send(report)
        if ok:
            state.notified = True
            state.terminal_status = detection.status
        save_state(self.state_path, state)

        if ok and detection.status == "success":
            state = self._handle_on_success(state, detection)
        return state

    def _step_label(self, step, index: int) -> str:
        return step.name or f"step-{index + 1}"

    def _handle_on_success(
        self, state: MonitorState, detection: DetectionResult
    ) -> MonitorState:
        if detection.status != "success":
            return state
        steps = self.job.on_success_steps
        if not steps:
            return state
        if state.extra.get("on_success_executed"):
            logger.info("on_success already executed; skipping.")
            return state

        step_results = []
        handed_off = False

        for index, step in enumerate(steps):
            label = self._step_label(step, index)
            result = execute_on_success_step(
                self.job, step, dry_run=self.dry_run_notify
            )
            step_results.append(
                {
                    "name": label,
                    "ok": result.ok,
                    "exit_code": result.exit_code,
                    "error": result.error,
                }
            )

            if result.dry_run:
                continue

            if not result.ok:
                excerpt = result.stderr[-500:] if result.stderr else result.stdout[-500:]
                msg = self._chain_message(
                    "chain_failed",
                    {
                        "parent": self.job.name,
                        "step_label": label,
                        "exit_code": result.exit_code,
                        "error_excerpt": excerpt or "无",
                    },
                )
                self._send(msg)
                break

            chain = step.chain_monitor
            if chain is None:
                continue

            if result.manifest is None:
                msg = self._chain_message(
                    "chain_manifest_missing",
                    {"parent": self.job.name, "step_label": label},
                )
                self._send(msg)
                break

            remaining = steps[index + 1 :]
            chain_result = start_chained_monitor(
                self.job_config_path,
                self.job,
                chain,
                result.manifest,
                dry_run=False,
                remaining_steps=remaining or None,
            )
            state.extra["chained_monitor_config"] = (
                str(chain_result.config_path) if chain_result.config_path else None
            )
            state.extra["chained_monitor_ok"] = chain_result.ok
            if chain_result.error:
                state.extra["chained_monitor_error"] = chain_result.error

            if chain_result.ok:
                remaining_note = (
                    f"，后续 {len(remaining)} 步已写入下游配置"
                    if remaining
                    else ""
                )
                msg = self._chain_message(
                    "chain_success",
                    {
                        "parent": self.job.name,
                        "child": chain_result.job_name,
                        "step_label": label,
                        "remaining_note": remaining_note,
                        "log_path": result.manifest.log_path,
                        "config_path": chain_result.config_path,
                    },
                )
            else:
                msg = self._chain_message(
                    "chain_monitor_failed",
                    {
                        "parent": self.job.name,
                        "step_label": label,
                        "error": chain_result.error or "未知错误",
                    },
                )
            self._send(msg)
            handed_off = True
            break
        else:
            if not self.dry_run_notify and step_results:
                names = ", ".join(r["name"] for r in step_results)
                msg = self._chain_message(
                    "chain_complete",
                    {"parent": self.job.name, "step_names": names},
                )
                self._send(msg)

        state.extra["on_success_executed"] = not self.dry_run_notify
        state.extra["on_success_ok"] = all(r["ok"] for r in step_results)
        state.extra["on_success_steps"] = step_results
        state.extra["on_success_handed_off"] = handed_off
        save_state(self.state_path, state)
        return state

    def run(self) -> int:
        state = self._load_or_create_state()
        if state.notified:
            logger.info("Job already completed and notified.")
            return 0

        interval = self.job.poll_interval_seconds or self.app.defaults.poll_interval_seconds
        logger.info(
            "Monitoring %s every %ss (notify_each_poll=%s)",
            self.job.name,
            interval,
            self.job.notify_each_poll,
        )

        while True:
            state = self.poll_once(state)
            if state.notified:
                logger.info("Terminal notification sent. Exiting.")
                return 0
            if self.run_once:
                logger.info("Run once complete; still running.")
                return 0
            time.sleep(interval)
