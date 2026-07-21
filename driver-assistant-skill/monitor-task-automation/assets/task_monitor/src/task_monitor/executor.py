from __future__ import annotations

import json
import logging
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional

from task_monitor.config_loader import JobConfig, OnSuccessStepConfig

logger = logging.getLogger(__name__)

CHAIN_PREFIX = "TASK_MONITOR_CHAIN="


@dataclass
class ChainManifest:
    log_path: Path
    pid_path: Path
    output_dir: Path

    def to_dict(self) -> Dict[str, str]:
        return {
            "log_path": str(self.log_path),
            "pid_path": str(self.pid_path),
            "output_dir": str(self.output_dir),
        }


@dataclass
class OnSuccessResult:
    ok: bool
    exit_code: int
    stdout: str = ""
    stderr: str = ""
    manifest: Optional[ChainManifest] = None
    error: Optional[str] = None
    dry_run: bool = False
    skipped: bool = False


def build_template_context(job: JobConfig) -> Dict[str, str]:
    return {
        "output_dir": str(job.output_dir or ""),
        "log_path": str(job.log_path),
        "pid_path": str(job.pid_path or ""),
        "job_name": job.name,
        "workspace_root": str(job.workspace_root or ""),
    }


def apply_template(text: str, context: Dict[str, str]) -> str:
    result = text
    for key, value in context.items():
        result = result.replace("{" + key + "}", value)
    return result


def parse_chain_manifest(stdout: str) -> Optional[ChainManifest]:
    for line in reversed(stdout.splitlines()):
        line = line.strip()
        if not line.startswith(CHAIN_PREFIX):
            continue
        payload = line[len(CHAIN_PREFIX) :]
        try:
            data = json.loads(payload)
        except json.JSONDecodeError as exc:
            logger.error("Invalid TASK_MONITOR_CHAIN JSON: %s", exc)
            return None
        if not isinstance(data, dict):
            logger.error("TASK_MONITOR_CHAIN must be a JSON object")
            return None
        try:
            return ChainManifest(
                log_path=Path(str(data["log_path"])).expanduser().resolve(),
                pid_path=Path(str(data["pid_path"])).expanduser().resolve(),
                output_dir=Path(str(data["output_dir"])).expanduser().resolve(),
            )
        except KeyError as exc:
            logger.error("TASK_MONITOR_CHAIN missing field: %s", exc)
            return None
    return None


def _resolve_command(step: OnSuccessStepConfig, context: Dict[str, str]) -> tuple[str, Optional[Path]]:
    if step.script:
        script = Path(str(step.script))
        if not script.is_file():
            raise FileNotFoundError(f"on_success script not found: {script}")
        cmd = apply_template(str(script), context)
        return cmd, step.working_dir
    if step.shell:
        return apply_template(step.shell, context), step.working_dir
    raise ValueError("on_success step requires shell or script")


def execute_on_success_step(
    job: JobConfig,
    step: OnSuccessStepConfig,
    *,
    dry_run: bool = False,
) -> OnSuccessResult:
    context = build_template_context(job)
    try:
        command, working_dir = _resolve_command(step, context)
    except (ValueError, FileNotFoundError) as exc:
        return OnSuccessResult(ok=False, exit_code=1, error=str(exc))

    if dry_run:
        logger.info("Dry-run on_success command: %s (cwd=%s)", command, working_dir)
        return OnSuccessResult(ok=True, exit_code=0, dry_run=True)

    logger.info("Executing on_success: %s (cwd=%s)", command, working_dir)
    env = os.environ.copy()
    env["OUTPUT_DIR"] = str(job.output_dir or "")
    env["WORKSPACE_ROOT"] = str(job.workspace_root or "")
    env["JOB_NAME"] = job.name
    if step.name:
        env["STEP_NAME"] = step.name
    try:
        completed = subprocess.run(
            ["bash", "-lc", command],
            cwd=str(working_dir) if working_dir else None,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError as exc:
        return OnSuccessResult(ok=False, exit_code=1, error=str(exc))

    stdout = completed.stdout or ""
    stderr = completed.stderr or ""
    manifest = parse_chain_manifest(stdout) if completed.returncode == 0 else None

    if completed.returncode != 0:
        logger.error(
            "on_success failed with exit code %s: %s",
            completed.returncode,
            stderr[-500:] if stderr else stdout[-500:],
        )

    return OnSuccessResult(
        ok=completed.returncode == 0,
        exit_code=completed.returncode,
        stdout=stdout,
        stderr=stderr,
        manifest=manifest,
    )


def execute_on_success(
    job: JobConfig,
    *,
    dry_run: bool = False,
) -> OnSuccessResult:
    if not job.on_success_steps:
        return OnSuccessResult(ok=True, exit_code=0, skipped=True)
    return execute_on_success_step(job, job.on_success_steps[0], dry_run=dry_run)
