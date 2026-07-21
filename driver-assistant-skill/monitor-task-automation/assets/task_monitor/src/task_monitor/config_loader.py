from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config" / "default.yaml"
PROFILES_PATH = PROJECT_ROOT / "config" / "task-profiles.yaml"


@dataclass
class LLMConfig:
    api_url: str
    api_key: str
    model: str
    temperature: float = 0.2
    max_tokens: int = 2500
    timeout: float = 60.0


@dataclass
class DefaultsConfig:
    poll_interval_seconds: int = 900


@dataclass
class AppConfig:
    llm: LLMConfig
    webhook_url: str
    defaults: DefaultsConfig


@dataclass
class ChainMonitorConfig:
    task_type: str
    name_template: str = "monitor-next-{timestamp}"
    poll_interval_seconds: Optional[int] = None
    notify_each_poll: bool = False
    webhook_url: Optional[str] = None


@dataclass
class OnSuccessStepConfig:
    name: Optional[str] = None
    working_dir: Optional[Path] = None
    shell: Optional[str] = None
    script: Optional[Path] = None
    chain_monitor: Optional[ChainMonitorConfig] = None


# Backward-compatible alias
OnSuccessConfig = OnSuccessStepConfig


@dataclass
class JobConfig:
    name: str
    task_type: str
    log_path: Path
    pid_path: Optional[Path] = None
    output_dir: Optional[Path] = None
    poll_interval_seconds: int = 900
    notify_each_poll: bool = False
    webhook_url: Optional[str] = None
    workspace_root: Optional[Path] = None
    on_success_steps: List[OnSuccessStepConfig] = field(default_factory=list)
    custom: Dict[str, Any] = field(default_factory=dict)


def _load_yaml(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    if not isinstance(data, dict):
        raise ValueError(f"Expected mapping in {path}")
    return data


def load_app_config(path: Optional[Path] = None) -> AppConfig:
    cfg_path = path or DEFAULT_CONFIG_PATH
    if not cfg_path.exists():
        example = PROJECT_ROOT / "config" / "default.yaml.example"
        raise FileNotFoundError(
            f"Missing {cfg_path}. Copy {example} to {cfg_path} and edit."
        )
    raw = _load_yaml(cfg_path)
    llm_raw = raw.get("llm", {})
    defaults_raw = raw.get("defaults", {})
    webhook_raw = raw.get("webhook", {})
    return AppConfig(
        llm=LLMConfig(
            api_url=str(llm_raw.get("api_url", "")),
            api_key=str(llm_raw.get("api_key", "")),
            model=str(llm_raw.get("model", "")),
            temperature=float(llm_raw.get("temperature", 0.2)),
            max_tokens=int(llm_raw.get("max_tokens", 2500)),
            timeout=float(llm_raw.get("timeout", 60)),
        ),
        webhook_url=str(webhook_raw.get("url", "")),
        defaults=DefaultsConfig(
            poll_interval_seconds=int(defaults_raw.get("poll_interval_seconds", 900)),
        ),
    )


def infer_workspace_root(log_path: Path) -> Path:
    """Infer workspace root from rag_synthetic/output/{ts}/logs/*.log layout."""
    parts = log_path.parts
    for idx, part in enumerate(parts):
        if part == "output" and idx >= 1:
            return Path(*parts[:idx])
    return log_path.parent.parent.parent.parent


def _parse_chain_monitor(raw: Dict[str, Any]) -> ChainMonitorConfig:
    interval_raw = raw.get("poll_interval_seconds")
    return ChainMonitorConfig(
        task_type=str(raw["task_type"]),
        name_template=str(raw.get("name_template", "monitor-next-{timestamp}")),
        poll_interval_seconds=int(interval_raw) if interval_raw is not None else None,
        notify_each_poll=bool(raw.get("notify_each_poll", False)),
        webhook_url=raw.get("webhook_url"),
    )


def _parse_on_success_step(raw: Dict[str, Any]) -> Optional[OnSuccessStepConfig]:
    working_dir_raw = raw.get("working_dir")
    working_dir = (
        Path(str(working_dir_raw)).expanduser().resolve()
        if working_dir_raw
        else None
    )
    script_raw = raw.get("script")
    script = Path(str(script_raw)).expanduser().resolve() if script_raw else None
    shell = raw.get("shell")
    if shell is not None:
        shell = str(shell)
    chain_raw = raw.get("chain_monitor")
    chain_monitor = _parse_chain_monitor(chain_raw) if chain_raw else None
    name_raw = raw.get("name")
    name = str(name_raw) if name_raw else None
    if not shell and not script:
        return None
    return OnSuccessStepConfig(
        name=name,
        working_dir=working_dir,
        shell=shell,
        script=script,
        chain_monitor=chain_monitor,
    )


def _parse_on_success_steps(raw: Any) -> List[OnSuccessStepConfig]:
    if not raw:
        return []
    if isinstance(raw, list):
        steps: List[OnSuccessStepConfig] = []
        for item in raw:
            if not isinstance(item, dict):
                raise ValueError("Each on_success step must be a mapping")
            step = _parse_on_success_step(item)
            if step is not None:
                steps.append(step)
        return steps
    if isinstance(raw, dict):
        steps_raw = raw.get("steps")
        if steps_raw is not None:
            if not isinstance(steps_raw, list):
                raise ValueError("on_success.steps must be a list")
            return _parse_on_success_steps(steps_raw)
        step = _parse_on_success_step(raw)
        return [step] if step is not None else []
    raise ValueError("on_success must be a mapping or list of mappings")


def load_job_config(path: Path) -> JobConfig:
    raw = _load_yaml(path)
    log_path = Path(str(raw["log_path"])).expanduser().resolve()
    pid_path_raw = raw.get("pid_path")
    pid_path = (
        Path(str(pid_path_raw)).expanduser().resolve()
        if pid_path_raw
        else log_path.parent / f"{log_path.stem}.pid"
    )
    output_dir_raw = raw.get("output_dir")
    output_dir = (
        Path(str(output_dir_raw)).expanduser().resolve()
        if output_dir_raw
        else log_path.parent.parent
    )
    workspace_root_raw = raw.get("workspace_root")
    workspace_root = (
        Path(str(workspace_root_raw)).expanduser().resolve()
        if workspace_root_raw
        else infer_workspace_root(log_path)
    )
    steps_raw = raw.get("on_success_steps")
    if steps_raw is None:
        steps_raw = raw.get("on_success")
    on_success_steps = _parse_on_success_steps(steps_raw)
    return JobConfig(
        name=str(raw.get("name", log_path.stem)),
        task_type=str(raw.get("task_type", "custom")),
        log_path=log_path,
        pid_path=pid_path,
        output_dir=output_dir,
        poll_interval_seconds=int(raw.get("poll_interval_seconds", 900)),
        notify_each_poll=bool(raw.get("notify_each_poll", False)),
        webhook_url=raw.get("webhook_url"),
        workspace_root=workspace_root,
        on_success_steps=on_success_steps,
        custom=dict(raw.get("custom") or {}),
    )


def parse_interval(value: str | int) -> int:
    if isinstance(value, int):
        return max(1, value)
    text = str(value).strip().lower()
    if text.isdigit():
        return max(1, int(text))
    if text.endswith("s"):
        return max(1, int(text[:-1]))
    if text.endswith("m"):
        return max(1, int(text[:-1]) * 60)
    if text.endswith("h"):
        return max(1, int(text[:-1]) * 3600)
    raise ValueError(f"Unsupported interval: {value}")


def job_state_path(job_config_path: Path) -> Path:
    return job_config_path.with_suffix(".state.json")


def monitor_pid_path(job_config_path: Path) -> Path:
    return job_config_path.with_suffix(".monitor.pid")
