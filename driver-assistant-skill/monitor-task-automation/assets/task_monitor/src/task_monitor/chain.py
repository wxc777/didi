from __future__ import annotations

import logging
import subprocess
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import List, Optional

import yaml

from task_monitor.config_loader import (
    ChainMonitorConfig,
    JobConfig,
    OnSuccessStepConfig,
    PROJECT_ROOT,
)
from task_monitor.executor import ChainManifest

logger = logging.getLogger(__name__)


@dataclass
class ChainedMonitorResult:
    ok: bool
    config_path: Optional[Path] = None
    job_name: Optional[str] = None
    error: Optional[str] = None
    dry_run: bool = False


def _format_timestamp() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def step_to_dict(step: OnSuccessStepConfig) -> dict:
    payload: dict = {}
    if step.name:
        payload["name"] = step.name
    if step.working_dir:
        payload["working_dir"] = str(step.working_dir)
    if step.script:
        payload["script"] = str(step.script)
    if step.shell:
        payload["shell"] = step.shell
    if step.chain_monitor:
        chain = step.chain_monitor
        chain_payload: dict = {"task_type": chain.task_type}
        if chain.name_template != "monitor-next-{timestamp}":
            chain_payload["name_template"] = chain.name_template
        if chain.poll_interval_seconds is not None:
            chain_payload["poll_interval_seconds"] = chain.poll_interval_seconds
        if chain.notify_each_poll:
            chain_payload["notify_each_poll"] = chain.notify_each_poll
        if chain.webhook_url is not None:
            chain_payload["webhook_url"] = chain.webhook_url
        payload["chain_monitor"] = chain_payload
    return payload


def build_chained_job_yaml(
    parent: JobConfig,
    chain: ChainMonitorConfig,
    manifest: ChainManifest,
    *,
    timestamp: Optional[str] = None,
    remaining_steps: Optional[List[OnSuccessStepConfig]] = None,
) -> tuple[str, dict]:
    ts = timestamp or _format_timestamp()
    job_name = chain.name_template.replace("{timestamp}", ts)
    poll_interval = (
        chain.poll_interval_seconds
        if chain.poll_interval_seconds is not None
        else parent.poll_interval_seconds
    )
    webhook_url = chain.webhook_url if chain.webhook_url is not None else parent.webhook_url
    payload = {
        "name": job_name,
        "task_type": chain.task_type,
        "log_path": str(manifest.log_path),
        "pid_path": str(manifest.pid_path),
        "output_dir": str(manifest.output_dir),
        "poll_interval_seconds": poll_interval,
        "notify_each_poll": chain.notify_each_poll,
        "webhook_url": webhook_url,
    }
    if parent.workspace_root:
        payload["workspace_root"] = str(parent.workspace_root)
    if remaining_steps:
        payload["on_success"] = {"steps": [step_to_dict(s) for s in remaining_steps]}
    return job_name, payload


def write_chained_job_config(
    parent_config_path: Path,
    parent: JobConfig,
    chain: ChainMonitorConfig,
    manifest: ChainManifest,
    *,
    remaining_steps: Optional[List[OnSuccessStepConfig]] = None,
) -> Path:
    job_name, payload = build_chained_job_yaml(
        parent, chain, manifest, remaining_steps=remaining_steps
    )
    runs_dir = parent_config_path.parent
    config_path = runs_dir / f"{job_name}.yaml"
    with config_path.open("w", encoding="utf-8") as fh:
        yaml.safe_dump(payload, fh, allow_unicode=True, sort_keys=False)
    logger.info("Wrote chained monitor config: %s", config_path)
    return config_path


def start_chained_monitor(
    parent_config_path: Path,
    parent: JobConfig,
    chain: ChainMonitorConfig,
    manifest: ChainManifest,
    *,
    dry_run: bool = False,
    remaining_steps: Optional[List[OnSuccessStepConfig]] = None,
) -> ChainedMonitorResult:
    try:
        config_path = write_chained_job_config(
            parent_config_path,
            parent,
            chain,
            manifest,
            remaining_steps=remaining_steps,
        )
        job_name, _ = build_chained_job_yaml(
            parent, chain, manifest, remaining_steps=remaining_steps
        )
    except OSError as exc:
        return ChainedMonitorResult(ok=False, error=str(exc))

    if dry_run:
        logger.info("Dry-run chained monitor start: %s", config_path)
        return ChainedMonitorResult(
            ok=True,
            config_path=config_path,
            job_name=job_name,
            dry_run=True,
        )

    monitor_log = config_path.with_suffix(".monitor.log")
    cmd = [
        "task-monitor",
        "start",
        "--config",
        str(config_path),
    ]
    logger.info("Starting chained monitor: %s", " ".join(cmd))
    try:
        with monitor_log.open("a", encoding="utf-8") as log_fh:
            proc = subprocess.Popen(
                cmd,
                stdout=log_fh,
                stderr=subprocess.STDOUT,
                cwd=str(PROJECT_ROOT),
                start_new_session=True,
            )
    except OSError as exc:
        return ChainedMonitorResult(
            ok=False,
            config_path=config_path,
            job_name=job_name,
            error=str(exc),
        )

    logger.info("Chained monitor started PID %s for %s", proc.pid, job_name)
    return ChainedMonitorResult(
        ok=True,
        config_path=config_path,
        job_name=job_name,
    )
