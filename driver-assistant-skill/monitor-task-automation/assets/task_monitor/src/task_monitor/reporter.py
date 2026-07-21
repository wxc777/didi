from __future__ import annotations

import hashlib
from typing import Optional

from task_monitor.artifacts import ArtifactSummary
from task_monitor.config_loader import LLMConfig
from task_monitor.detector import DetectionResult, format_duration
from task_monitor.issues import IssueSummary
from task_monitor.llm_client import call_llm
from task_monitor.notifier import NotifyMessage
from task_monitor.notify_templates import (
    NotifyTemplate,
    artifacts_to_markdown,
    build_report_context,
    issues_to_markdown,
    render_final_message,
    render_progress_message,
)
from task_monitor.profiles import TaskProfile


PROGRESS_SYSTEM = (
    "你是任务监控助手。根据结构化事实生成简洁中文进度报告，使用 Markdown 格式（标题用 ##、列表用 -、重点用 **）。"
    "日志问题只报告 ERROR/WARNING 数量，不展开具体日志文本。不要编造未提供的数据。若某块信息缺失，写「暂无」。"
)

FINAL_SYSTEM = (
    "你是任务监控助手。根据结构化事实生成终态报告，必须覆盖三块："
    "1) 运行结果 2) 执行成果 3) 日志问题。"
    "日志问题只报告 ERROR/WARNING 数量，不展开具体日志文本。"
    "使用 Markdown 格式（## 标题、- 列表、** 强调），适合飞书 lark_md 消息。不要编造未提供的数据。"
)

ISSUE_ANALYSIS_ERROR_THRESHOLD = 20
ISSUE_ANALYSIS_WARNING_THRESHOLD = 50

ISSUE_ANALYSIS_SYSTEM = (
    "你是日志异常分析助手。根据监控统计和少量内部样例生成简短中文分析。"
    "只输出 2-3 条 Markdown 列表。不要逐条引用、复述或粘贴原始日志文本；只概括可能问题类型、影响和建议。"
)


def _status_label(status: str) -> str:
    return {"success": "成功", "failed": "失败", "running": "运行中"}.get(
        status, status
    )


def _facts_block(
    job_name: str,
    log_path: str,
    detection: DetectionResult,
    issues: IssueSummary,
    artifacts: ArtifactSummary,
    poll_count: int,
    new_lines: int,
) -> str:
    duration = format_duration(detection.first_timestamp, detection.last_timestamp)
    lines = [
        f"任务: {job_name}",
        f"日志: {log_path}",
        f"状态: {_status_label(detection.status)}",
        f"当前阶段: {detection.stage or '未知'}",
        f"检查次数: {poll_count}",
        f"新增日志行: {new_lines}",
        f"耗时: {duration or '未知'}",
        f"进程 PID: {detection.pid if detection.pid is not None else '无'}",
        f"进程存活: {detection.process_alive if detection.process_alive is not None else '未知'}",
        "",
        "最近 meaningful 日志:",
    ]
    if detection.meaningful_lines:
        lines.extend(f"- {ln}" for ln in detection.meaningful_lines[-3:])
    else:
        lines.append("- 暂无")
    lines.extend(["", "执行成果:", artifacts.to_text(), "", "日志问题:", issues_to_markdown(issues)])
    return "\n".join(lines)


def _needs_issue_analysis(issues: IssueSummary) -> bool:
    return (
        issues.error_count >= ISSUE_ANALYSIS_ERROR_THRESHOLD
        or issues.warning_count >= ISSUE_ANALYSIS_WARNING_THRESHOLD
    )


def _issue_analysis_facts(issues: IssueSummary) -> str:
    lines = [
        f"ERROR 行数: {issues.error_count}",
        f"WARNING 行数: {issues.warning_count}",
    ]
    if issues.pattern_counts:
        lines.append("Issue pattern 计数:")
        for label, count in sorted(issues.pattern_counts.items()):
            lines.append(f"- {label}: {count}")
    if issues.error_samples:
        lines.append("内部参考 ERROR 样例（不要在输出中逐条引用原文）:")
        lines.extend(f"- {sample}" for sample in issues.error_samples[:5])
    if issues.warning_samples:
        lines.append("内部参考 WARNING 样例（不要在输出中逐条引用原文）:")
        lines.extend(f"- {sample}" for sample in issues.warning_samples[:5])
    if issues.traceback_excerpt:
        lines.append("内部参考 Traceback 摘要（不要在输出中粘贴原文）:")
        lines.append(issues.traceback_excerpt[:800])
    return "\n".join(lines)


def _build_issue_analysis(llm: LLMConfig, issues: IssueSummary, use_llm: bool) -> str:
    if not use_llm or not _needs_issue_analysis(issues):
        return ""
    llm_text = call_llm(
        llm,
        ISSUE_ANALYSIS_SYSTEM,
        "日志 ERROR/WARNING 数量较高，请生成插入终态报告「日志问题」下的简要分析。"
        "不要输出原始日志行，不要输出 traceback 原文。\n\n"
        f"{_issue_analysis_facts(issues)}",
    )
    if not llm_text:
        return ""
    return f"\n\n### 异常简析\n{llm_text.strip()}"


def _fallback_progress_markdown(
    detection: DetectionResult,
    issues: IssueSummary,
    artifacts: ArtifactSummary,
    poll_count: int,
    new_lines: int,
) -> str:
    return "\n".join(
        [
            f"**状态**: 运行中",
            f"**阶段**: {detection.stage or '未知'}",
            f"**耗时**: {format_duration(detection.first_timestamp, detection.last_timestamp) or '未知'}",
            f"**新增日志行**: {new_lines}",
            "",
            "### 执行成果",
            artifacts_to_markdown(artifacts),
            "",
            "### 日志问题",
            issues_to_markdown(issues),
        ]
    )


def _fallback_final_markdown(
    detection: DetectionResult,
    issues: IssueSummary,
    artifacts: ArtifactSummary,
) -> str:
    return "\n".join(
        [
            "## 运行结果",
            f"- **状态**: {_status_label(detection.status)}",
            f"- **耗时**: {format_duration(detection.first_timestamp, detection.last_timestamp) or '未知'}",
            f"- **成功标记**: {detection.success_marker or '无'}",
            f"- **失败原因**: {detection.failure_reason or '无'}",
            "",
            "## 执行成果",
            artifacts_to_markdown(artifacts),
            "",
            "## 日志问题",
            issues_to_markdown(issues),
            "",
            "监控任务已结束，监控进程将退出。",
        ]
    )


def build_progress_report(
    llm: LLMConfig,
    job_name: str,
    log_path: str,
    detection: DetectionResult,
    issues: IssueSummary,
    artifacts: ArtifactSummary,
    poll_count: int,
    new_lines: int,
    use_llm: bool = True,
    template: Optional[NotifyTemplate] = None,
    profile: Optional[TaskProfile] = None,
) -> NotifyMessage:
    if template is not None:
        msg = render_progress_message(
            template, job_name, log_path, detection, issues, artifacts, poll_count, new_lines
        )
        if use_llm:
            ctx = build_report_context(
                job_name, log_path, detection, issues, artifacts, template, poll_count, new_lines
            )
            facts = _facts_block(
                job_name, log_path, detection, issues, artifacts, poll_count, new_lines
            )
            llm_text = call_llm(
                llm,
                PROGRESS_SYSTEM,
                f"请基于以下事实写进度报告 Markdown 正文（不含标题）：\n\n{facts}",
            )
            if llm_text:
                msg = NotifyMessage(
                    title=msg.title,
                    markdown=f"{llm_text}\n\n---\n\n{msg.markdown}",
                    header_color=msg.header_color,
                )
        return msg

    title = f"【任务进度】{job_name} — 第 {poll_count} 次检查"
    facts = _facts_block(
        job_name, log_path, detection, issues, artifacts, poll_count, new_lines
    )
    if use_llm:
        llm_text = call_llm(
            llm,
            PROGRESS_SYSTEM,
            f"请基于以下事实写进度报告 Markdown 正文（不含标题）：\n\n{facts}",
        )
        if llm_text:
            return NotifyMessage(
                title=title,
                markdown=f"{llm_text}\n\n---\n\n{_fallback_progress_markdown(detection, issues, artifacts, poll_count, new_lines)}",
                header_color="blue",
            )
    return NotifyMessage(
        title=title,
        markdown=_fallback_progress_markdown(detection, issues, artifacts, poll_count, new_lines),
        header_color="blue",
    )


def build_final_report(
    llm: LLMConfig,
    job_name: str,
    log_path: str,
    detection: DetectionResult,
    issues: IssueSummary,
    artifacts: ArtifactSummary,
    use_llm: bool = True,
    template: Optional[NotifyTemplate] = None,
    append_text: Optional[str] = None,
) -> NotifyMessage:
    if template is not None:
        issue_analysis = _build_issue_analysis(llm, issues, use_llm)
        msg = render_final_message(
            template,
            job_name,
            log_path,
            detection,
            issues,
            artifacts,
            append_text=append_text,
            log_issue_analysis_md=issue_analysis,
        )
        return msg

    title = f"【任务完成】{job_name} — {_status_label(detection.status)}"
    color = "green" if detection.status == "success" else "red"
    facts = _facts_block(job_name, log_path, detection, issues, artifacts, 0, 0)
    body = _fallback_final_markdown(detection, issues, artifacts)
    if use_llm:
        llm_text = call_llm(
            llm,
            FINAL_SYSTEM,
            f"请基于以下事实写终态报告 Markdown 正文（不含标题），必须包含运行结果、执行成果、日志问题三块：\n\n{facts}",
        )
        if llm_text:
            body = f"{llm_text}\n\n---\n\n{body}"
    if append_text:
        body = body + "\n\n" + append_text
    return NotifyMessage(title=title, markdown=body, header_color=color)


def progress_hash(message: NotifyMessage) -> str:
    return hashlib.sha256(f"{message.title}\n{message.markdown}".encode("utf-8")).hexdigest()[:16]
