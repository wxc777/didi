from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml

from task_monitor.artifacts import ArtifactSummary
from task_monitor.config_loader import PROJECT_ROOT
from task_monitor.detector import DetectionResult, format_duration
from task_monitor.issues import IssueSummary
from task_monitor.notifier import NotifyMessage

TEMPLATES_DIR = PROJECT_ROOT / "config" / "notify-templates"


@dataclass
class NotifyTemplate:
    name: str
    project_label: str
    header_color: Dict[str, str]
    sections: Dict[str, Dict[str, str]]

    def render(self, section: str, context: Dict[str, Any]) -> NotifyMessage:
        block = self.sections.get(section)
        if not block:
            raise KeyError(f"Unknown template section: {section}")
        title = _render_text(block["title"], context)
        body = _render_text(block["body"], context)
        color_key = _section_color_key(section)
        header_color = self.header_color.get(color_key, "blue")
        return NotifyMessage(title=title, markdown=body, header_color=header_color)


def _section_color_key(section: str) -> str:
    if section == "progress":
        return "progress"
    if section == "final":
        return "final_success"
    if section.startswith("chain"):
        if "failed" in section or section == "chain_manifest_missing":
            return "chain_failed"
        return "chain"
    return "progress"


def _render_text(template: str, context: Dict[str, Any]) -> str:
    class SafeDict(dict):
        def __missing__(self, key: str) -> str:
            return "暂无"

    return template.format_map(SafeDict(context))


def load_notify_template(name: str, templates_dir: Optional[Path] = None) -> NotifyTemplate:
    base = templates_dir or TEMPLATES_DIR
    path = base / f"{name}.yaml"
    if not path.exists():
        raise FileNotFoundError(f"Notify template not found: {path}")
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    sections: Dict[str, Dict[str, str]] = {}
    for key in (
        "progress",
        "final",
        "chain_success",
        "chain_failed",
        "chain_manifest_missing",
        "chain_monitor_failed",
        "chain_complete",
    ):
        block = raw.get(key)
        if isinstance(block, dict) and block.get("title") and block.get("body"):
            sections[key] = {"title": str(block["title"]), "body": str(block["body"])}
    return NotifyTemplate(
        name=str(raw.get("name", name)),
        project_label=str(raw.get("project_label", name)),
        header_color=dict(raw.get("header_color") or {}),
        sections=sections,
    )


def resolve_notify_template(task_type: str, custom: Optional[Dict[str, Any]] = None) -> Optional[NotifyTemplate]:
    custom = custom or {}
    template_name = custom.get("notify_template")
    if not template_name:
        mapping = {
            "generate-testset": "rag_synthetic",
            "run-eval": "rag_eval_v2",
        }
        template_name = mapping.get(task_type)
    if not template_name:
        return None
    try:
        return load_notify_template(str(template_name))
    except FileNotFoundError:
        return None


def _status_label(status: str) -> str:
    return {"success": "成功", "failed": "失败", "running": "运行中"}.get(status, status)


def _process_alive_label(alive: Optional[bool]) -> str:
    if alive is True:
        return "存活"
    if alive is False:
        return "已退出"
    return "未知"


def _issue_overview(issues: IssueSummary) -> str:
    return f"ERROR {issues.error_count} / WARNING {issues.warning_count}"


def _artifact_value(artifacts: ArtifactSummary, label: str, default: str = "暂无") -> str:
    for item in artifacts.items:
        if item.label == label:
            if not item.ready or item.value is None:
                return default
            return str(item.value)
    return default


def _artifact_detail(artifacts: ArtifactSummary, label: str, default: str = "暂无") -> str:
    for item in artifacts.items:
        if item.label == label:
            if not item.ready:
                return default
            return item.detail or default
    return default


def _artifact_dict(artifacts: ArtifactSummary, label: str) -> Dict[str, Any]:
    for item in artifacts.items:
        if item.label == label and item.ready and isinstance(item.value, dict):
            return item.value
    return {}


def _format_percent(value: Any) -> str:
    if not isinstance(value, (int, float)):
        return "暂无"
    return f"{float(value) * 100:.2f}%"


def _format_number(value: Any, suffix: str = "", decimals: int = 1) -> str:
    if not isinstance(value, (int, float)):
        return "暂无"
    return f"{float(value):.{decimals}f}{suffix}"


def _format_integer(value: Any, suffix: str = "") -> str:
    if not isinstance(value, (int, float)):
        return "暂无"
    return f"{float(value):.0f}{suffix}"


def _fallback_rate_overview(metrics: Dict[str, Any]) -> str:
    fallback_rate = metrics.get("fallback_rate")
    if not isinstance(fallback_rate, dict) or not fallback_rate:
        return "暂无"
    pairs = [
        (str(key), val)
        for key, val in fallback_rate.items()
        if isinstance(val, (int, float))
    ]
    if not pairs:
        return "暂无"
    pairs.sort(key=lambda item: item[1], reverse=True)
    return "；".join(f"{key}: {_format_percent(val)}" for key, val in pairs[:3])


def artifacts_to_markdown(artifacts: ArtifactSummary) -> str:
    if not artifacts.items:
        return "（尚无可用成果）"
    lines: List[str] = []
    for item in artifacts.items:
        if not item.ready:
            lines.append(f"- **{item.label}**: 尚未生成")
            continue
        if item.detail:
            lines.append(f"- **{item.label}**: `{item.value}` ({item.detail})")
        else:
            lines.append(f"- **{item.label}**: `{item.value}`")
    return "\n".join(lines)


def issues_to_markdown(issues: IssueSummary) -> str:
    if issues.error_count == 0 and issues.warning_count == 0:
        return "暂无异常"
    return "\n".join(
        [
            f"- **ERROR 行数**: {issues.error_count}",
            f"- **WARNING 行数**: {issues.warning_count}",
        ]
    )


def format_eval_metrics_md(artifacts: ArtifactSummary) -> str:
    for item in artifacts.items:
        if item.label != "eval_metrics" or not item.ready or not isinstance(item.value, dict):
            continue
        metrics = item.value
        lines = []
        if "n_samples" in metrics:
            lines.append(f"- **样本数**: {metrics['n_samples']}")
        metric_keys = [
            k
            for k in metrics
            if k != "n_samples" and isinstance(metrics[k], (int, float))
        ]
        if metric_keys:
            lines.append("")
            lines.append("| 指标 | 分数 |")
            lines.append("| --- | --- |")
            for key in sorted(metric_keys):
                val = metrics[key]
                lines.append(f"| {key} | {val} |")
        if item.detail:
            lines.append("")
            lines.append(f"**结果文件**: `{item.detail}`")
        return "\n".join(lines) if lines else "（评测结果尚未生成）"
    return "（评测结果尚未生成）"


def meaningful_lines_md(lines: List[str]) -> str:
    if not lines:
        return "暂无"
    return "\n".join(f"- {ln}" for ln in lines[-3:])


def build_report_context(
    job_name: str,
    log_path: str,
    detection: DetectionResult,
    issues: IssueSummary,
    artifacts: ArtifactSummary,
    template: NotifyTemplate,
    poll_count: int = 0,
    new_lines: int = 0,
    log_issue_analysis_md: str = "",
) -> Dict[str, Any]:
    duration = format_duration(detection.first_timestamp, detection.last_timestamp) or "未知"
    eval_metrics = _artifact_dict(artifacts, "eval_metrics")
    return {
        "job_name": job_name,
        "log_path": log_path,
        "project_label": template.project_label,
        "status": detection.status,
        "status_label": _status_label(detection.status),
        "stage": detection.stage or "未知",
        "poll_count": poll_count,
        "new_lines": new_lines,
        "log_line_count": detection.log_line_count,
        "duration": duration,
        "pid": detection.pid if detection.pid is not None else "无",
        "process_alive": detection.process_alive,
        "process_alive_label": _process_alive_label(detection.process_alive),
        "success_marker": detection.success_marker or "无",
        "failure_reason": detection.failure_reason or "无",
        "issue_overview": _issue_overview(issues),
        "meaningful_lines_md": meaningful_lines_md(detection.meaningful_lines),
        "artifacts_md": artifacts_to_markdown(artifacts),
        "issues_md": issues_to_markdown(issues),
        "issues_text": issues_to_markdown(issues),
        "log_issue_analysis_md": log_issue_analysis_md,
        "sample_count": _artifact_value(artifacts, "sample_count"),
        "evalset_lines": _artifact_value(artifacts, "evalset_lines"),
        "evalset_path": _artifact_detail(artifacts, "evalset"),
        "eval_metrics_md": format_eval_metrics_md(artifacts),
        "eval_result_path": _artifact_detail(artifacts, "eval_metrics"),
        "eval_sample_count": eval_metrics.get("n_samples", "暂无"),
        "eval_context_precision": _format_percent(eval_metrics.get("ContextPrecision")),
        "eval_context_recall": _format_percent(eval_metrics.get("ContextRecall")),
        "eval_faithfulness": _format_percent(eval_metrics.get("Faithfulness")),
        "eval_answer_relevancy": _format_percent(eval_metrics.get("AnswerRelevancy")),
        "eval_rejection_accuracy": _format_percent(eval_metrics.get("RejectionAccuracy")),
        "eval_response_quality": _format_percent(eval_metrics.get("RagResponseQuality")),
        "eval_expression_structure": _format_percent(eval_metrics.get("ExpressionStructure")),
        "eval_expression_conciseness": _format_percent(eval_metrics.get("ExpressionConciseness")),
        "eval_latency_mean_ms": _format_integer(eval_metrics.get("latency_mean_ms"), "ms"),
        "eval_latency_p90_ms": _format_integer(eval_metrics.get("latency_p90_ms"), "ms"),
        "eval_react_iterations_mean": _format_number(eval_metrics.get("react_iterations_mean"), decimals=2),
        "eval_total_tokens_mean": _format_integer(eval_metrics.get("total_tokens_mean")),
        "eval_fallback_overview": _fallback_rate_overview(eval_metrics),
    }


def render_progress_message(
    template: NotifyTemplate,
    job_name: str,
    log_path: str,
    detection: DetectionResult,
    issues: IssueSummary,
    artifacts: ArtifactSummary,
    poll_count: int,
    new_lines: int,
) -> NotifyMessage:
    ctx = build_report_context(
        job_name, log_path, detection, issues, artifacts, template, poll_count, new_lines
    )
    return template.render("progress", ctx)


def render_final_message(
    template: NotifyTemplate,
    job_name: str,
    log_path: str,
    detection: DetectionResult,
    issues: IssueSummary,
    artifacts: ArtifactSummary,
    append_text: Optional[str] = None,
    log_issue_analysis_md: str = "",
) -> NotifyMessage:
    ctx = build_report_context(
        job_name,
        log_path,
        detection,
        issues,
        artifacts,
        template,
        log_issue_analysis_md=log_issue_analysis_md,
    )
    msg = template.render("final", ctx)
    color_key = "final_success" if detection.status == "success" else "final_failed"
    msg.header_color = template.header_color.get(color_key, msg.header_color)
    if append_text:
        msg = NotifyMessage(
            title=msg.title,
            markdown=msg.markdown + "\n\n" + append_text,
            header_color=msg.header_color,
        )
    return msg


def render_chain_message(template: NotifyTemplate, section: str, context: Dict[str, Any]) -> NotifyMessage:
    return template.render(section, context)
