from __future__ import annotations

import glob
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from task_monitor.config_loader import JobConfig
from task_monitor.profiles import TaskProfile


@dataclass
class ArtifactResult:
    label: str
    value: Any
    detail: Optional[str] = None
    ready: bool = True


@dataclass
class ArtifactSummary:
    items: List[ArtifactResult] = field(default_factory=list)

    def to_text(self) -> str:
        if not self.items:
            return "（尚无可用成果）"
        lines: List[str] = []
        for item in self.items:
            if not item.ready:
                lines.append(f"- {item.label}: 尚未生成")
                continue
            if item.detail:
                lines.append(f"- {item.label}: {item.value} ({item.detail})")
            else:
                lines.append(f"- {item.label}: {item.value}")
        return "\n".join(lines)


def _format_path(template: str, job: JobConfig) -> str:
    output_dir = str(job.output_dir or job.log_path.parent.parent)
    return template.replace("{output_dir}", output_dir).replace(
        "{log_path}", str(job.log_path)
    )


def _read_eval_result(path: Path) -> Dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    result: Dict[str, Any] = {}
    if "n_samples" in data:
        result["n_samples"] = data["n_samples"]
    metrics = data.get("metrics_mean") or {}
    if isinstance(metrics, dict):
        for key, val in metrics.items():
            if isinstance(val, (int, float)):
                result[key] = round(float(val), 4)
    if "fallback_rate" in data:
        result["fallback_rate"] = {
            key: round(float(val), 4)
            for key, val in data["fallback_rate"].items()
            if isinstance(val, (int, float))
        }
    latency = data.get("latency") or {}
    if isinstance(latency, dict):
        for source_key, result_key in (
            ("mean_ms", "latency_mean_ms"),
            ("p90_ms", "latency_p90_ms"),
            ("p99_ms", "latency_p99_ms"),
        ):
            val = latency.get(source_key)
            if isinstance(val, (int, float)):
                result[result_key] = round(float(val), 1)
    react_iterations = data.get("react_iterations") or {}
    if isinstance(react_iterations, dict) and isinstance(react_iterations.get("mean"), (int, float)):
        result["react_iterations_mean"] = round(float(react_iterations["mean"]), 2)
    total_tokens = ((data.get("rag_tokens") or {}).get("total_tokens") or {})
    if isinstance(total_tokens, dict) and isinstance(total_tokens.get("mean"), (int, float)):
        result["total_tokens_mean"] = round(float(total_tokens["mean"]), 1)
    return result


def _artifact_eval_result_json(spec: Dict[str, Any], job: JobConfig) -> ArtifactResult:
    label = str(spec.get("label", "eval_metrics"))
    pattern = _format_path(str(spec.get("glob", "{output_dir}/*_eval_result.json")), job)
    matches = sorted(glob.glob(pattern))
    if not matches:
        return ArtifactResult(label=label, value=None, ready=False)
    latest = Path(matches[-1])
    parsed = _read_eval_result(latest)
    return ArtifactResult(
        label=label,
        value=parsed,
        detail=str(latest),
        ready=True,
    )


def _artifact_grep_field(spec: Dict[str, Any], job: JobConfig) -> ArtifactResult:
    label = str(spec.get("label", "grep_field"))
    pattern = str(spec.get("pattern", ""))
    source = str(spec.get("source", "log"))
    path = job.log_path if source == "log" else Path(_format_path(str(spec.get("path", "")), job))
    if not path.exists():
        return ArtifactResult(label=label, value=None, ready=False)
    regex = re.compile(pattern)
    last_match = None
    with path.open("r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            match = regex.search(line)
            if match:
                last_match = match.group(1) if match.groups() else match.group(0)
    if last_match is None:
        return ArtifactResult(label=label, value=None, ready=False)
    return ArtifactResult(label=label, value=last_match, ready=True)


def _artifact_glob_json(spec: Dict[str, Any], job: JobConfig) -> ArtifactResult:
    label = str(spec.get("label", "json_metrics"))
    pattern = _format_path(str(spec.get("glob", "")), job)
    fields = list(spec.get("fields") or [])
    matches = sorted(glob.glob(pattern))
    if not matches:
        return ArtifactResult(label=label, value=None, ready=False)
    latest = Path(matches[-1])
    data = json.loads(latest.read_text(encoding="utf-8"))
    picked = {key: data.get(key) for key in fields if key in data}
    return ArtifactResult(label=label, value=picked, detail=str(latest), ready=True)


def _artifact_file_stat(spec: Dict[str, Any], job: JobConfig) -> ArtifactResult:
    label = str(spec.get("label", "file"))
    path = Path(_format_path(str(spec.get("path", "")), job))
    if not path.exists():
        return ArtifactResult(label=label, value=None, ready=False)
    size_mb = path.stat().st_size / (1024 * 1024)
    return ArtifactResult(
        label=label,
        value=f"{size_mb:.2f} MB",
        detail=str(path),
        ready=True,
    )


def _artifact_line_count(spec: Dict[str, Any], job: JobConfig) -> ArtifactResult:
    label = str(spec.get("label", "line_count"))
    path = Path(_format_path(str(spec.get("path", "")), job))
    if not path.exists():
        return ArtifactResult(label=label, value=None, ready=False)
    count = 0
    with path.open("r", encoding="utf-8", errors="replace") as fh:
        for _ in fh:
            count += 1
    return ArtifactResult(label=label, value=count, detail=str(path), ready=True)


_ARTIFACT_HANDLERS = {
    "eval_result_json": _artifact_eval_result_json,
    "grep_field": _artifact_grep_field,
    "glob_json": _artifact_glob_json,
    "file_stat": _artifact_file_stat,
    "line_count": _artifact_line_count,
}


def collect_artifacts(job: JobConfig, profile: TaskProfile) -> ArtifactSummary:
    summary = ArtifactSummary()
    for spec in profile.artifacts:
        artifact_type = str(spec.get("type", ""))
        handler = _ARTIFACT_HANDLERS.get(artifact_type)
        if handler is None:
            summary.items.append(
                ArtifactResult(
                    label=str(spec.get("label", artifact_type)),
                    value=f"unsupported type: {artifact_type}",
                    ready=False,
                )
            )
            continue
        summary.items.append(handler(spec, job))
    return summary
