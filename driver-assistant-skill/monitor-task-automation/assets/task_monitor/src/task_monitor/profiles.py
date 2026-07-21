from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml

from task_monitor.config_loader import PROFILES_PATH, JobConfig


@dataclass
class TaskProfile:
    name: str
    notify_template: Optional[str] = None
    success_markers: List[str] = field(default_factory=list)
    failure_markers: List[str] = field(default_factory=list)
    stage_patterns: List[Dict[str, str]] = field(default_factory=list)
    warning_allowlist: List[str] = field(default_factory=list)
    issue_patterns: List[Dict[str, str]] = field(default_factory=list)
    artifacts: List[Dict[str, Any]] = field(default_factory=list)


def _profile_from_dict(name: str, raw: Dict[str, Any]) -> TaskProfile:
    return TaskProfile(
        name=name,
        notify_template=raw.get("notify_template"),
        success_markers=list(raw.get("success_markers") or []),
        failure_markers=list(raw.get("failure_markers") or []),
        stage_patterns=list(raw.get("stage_patterns") or []),
        warning_allowlist=list(raw.get("warning_allowlist") or []),
        issue_patterns=list(raw.get("issue_patterns") or []),
        artifacts=list(raw.get("artifacts") or []),
    )


def load_builtin_profiles(path: Optional[Path] = None) -> Dict[str, TaskProfile]:
    profiles_path = path or PROFILES_PATH
    raw = yaml.safe_load(profiles_path.read_text(encoding="utf-8")) or {}
    profiles_raw = raw.get("profiles") or {}
    return {
        name: _profile_from_dict(name, cfg)
        for name, cfg in profiles_raw.items()
    }


def resolve_profile(job: JobConfig) -> TaskProfile:
    builtins = load_builtin_profiles()
    if job.task_type == "custom":
        custom = job.custom or {}
        return TaskProfile(
            name="custom",
            notify_template=custom.get("notify_template"),
            success_markers=list(custom.get("success_markers") or []),
            failure_markers=list(custom.get("failure_markers") or ["Traceback"]),
            stage_patterns=list(custom.get("stage_patterns") or []),
            warning_allowlist=list(custom.get("warning_allowlist") or []),
            issue_patterns=list(custom.get("issue_patterns") or []),
            artifacts=list(custom.get("artifacts") or []),
        )
    if job.task_type not in builtins:
        raise KeyError(f"Unknown task_type: {job.task_type}")
    base = builtins[job.task_type]
    if not job.custom:
        return base
    merged = {
        "notify_template": job.custom.get("notify_template", base.notify_template),
        "success_markers": job.custom.get("success_markers", base.success_markers),
        "failure_markers": job.custom.get("failure_markers", base.failure_markers),
        "stage_patterns": job.custom.get("stage_patterns", base.stage_patterns),
        "warning_allowlist": job.custom.get(
            "warning_allowlist", base.warning_allowlist
        ),
        "issue_patterns": job.custom.get("issue_patterns", base.issue_patterns),
        "artifacts": job.custom.get("artifacts", base.artifacts),
    }
    return _profile_from_dict(job.task_type, merged)
