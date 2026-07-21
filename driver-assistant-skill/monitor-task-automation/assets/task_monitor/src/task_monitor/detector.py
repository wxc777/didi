from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Tuple

from task_monitor.profiles import TaskProfile
from task_monitor.state import is_process_alive, read_pid

TQDM_RE = re.compile(r"\|\s*\d+/\d+\s*\[")
TIMESTAMP_RE = re.compile(
    r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})"
)


@dataclass
class DetectionResult:
    status: str  # running | success | failed
    stage: Optional[str] = None
    success_marker: Optional[str] = None
    failure_reason: Optional[str] = None
    pid: Optional[int] = None
    process_alive: Optional[bool] = None
    first_timestamp: Optional[str] = None
    last_timestamp: Optional[str] = None
    recent_lines: List[str] = field(default_factory=list)
    meaningful_lines: List[str] = field(default_factory=list)
    log_line_count: int = 0


def read_log_tail(path: Path, max_lines: int = 300) -> Tuple[List[str], int]:
    if not path.exists():
        return [], 0
    line_count = 0
    tail: List[str] = []
    with path.open("r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line_count += 1
            tail.append(line.rstrip("\n"))
            if len(tail) > max_lines:
                tail.pop(0)
    return tail, line_count


def read_log_first_timestamp(path: Path) -> Optional[str]:
    if not path.exists():
        return None
    with path.open("r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            match = TIMESTAMP_RE.match(line)
            if match:
                return match.group(1)
    return None


MAX_MEANINGFUL_LINE_LEN = 240


def truncate_log_line(line: str, max_len: int = MAX_MEANINGFUL_LINE_LEN) -> str:
    text = line.strip()
    if len(text) <= max_len:
        return text
    return text[: max_len - 3] + "..."


def is_meaningful_line(line: str) -> bool:
    if not line.strip():
        return False
    if TQDM_RE.search(line):
        return False
    if "it/s" in line and "%|" in line:
        return False
    return True


def detect_stage(lines: List[str], profile: TaskProfile) -> Optional[str]:
    for line in reversed(lines):
        for spec in profile.stage_patterns:
            pattern = spec.get("pattern", "")
            if pattern and re.search(pattern, line):
                return spec.get("label") or pattern
    for line in reversed(lines):
        step_match = re.search(r"Step (\d+/\d+)", line)
        if step_match:
            return f"step_{step_match.group(1)}"
    return None


def detect_status(
    log_path: Path,
    pid_path: Optional[Path],
    profile: TaskProfile,
) -> DetectionResult:
    lines, line_count = read_log_tail(log_path)
    text = "\n".join(lines)
    pid = read_pid(pid_path)
    alive = is_process_alive(pid)

    success_marker = None
    for marker in profile.success_markers:
        if marker and marker in text:
            success_marker = marker
            break

    first_ts = read_log_first_timestamp(log_path)
    last_ts = None
    for line in reversed(lines):
        match = TIMESTAMP_RE.match(line)
        if match:
            last_ts = match.group(1)
            break

    meaningful = [
        truncate_log_line(ln)
        for ln in lines
        if is_meaningful_line(ln)
    ][-5:]
    stage = detect_stage(lines, profile)

    if success_marker:
        return DetectionResult(
            status="success",
            stage=stage,
            success_marker=success_marker,
            pid=pid,
            process_alive=alive,
            first_timestamp=first_ts,
            last_timestamp=last_ts,
            recent_lines=lines[-10:],
            meaningful_lines=meaningful,
            log_line_count=line_count,
        )

    failure_reason = None
    if alive is False:
        failure_reason = "process_exited_without_success"
    elif lines:
        last_line = lines[-1]
        for marker in profile.failure_markers:
            if marker and marker in last_line:
                failure_reason = f"failure_marker:{marker}"
                break
        if failure_reason is None and "Traceback (most recent call last)" in text:
            if alive is False:
                failure_reason = "traceback_at_end"

    if failure_reason:
        return DetectionResult(
            status="failed",
            stage=stage,
            failure_reason=failure_reason,
            pid=pid,
            process_alive=alive,
            first_timestamp=first_ts,
            last_timestamp=last_ts,
            recent_lines=lines[-10:],
            meaningful_lines=meaningful,
            log_line_count=line_count,
        )

    return DetectionResult(
        status="running",
        stage=stage,
        pid=pid,
        process_alive=alive,
        first_timestamp=first_ts,
        last_timestamp=last_ts,
        recent_lines=lines[-10:],
        meaningful_lines=meaningful,
        log_line_count=line_count,
    )


def format_duration(first_ts: Optional[str], last_ts: Optional[str]) -> Optional[str]:
    if not first_ts or not last_ts:
        return None
    try:
        start = datetime.strptime(first_ts, "%Y-%m-%d %H:%M:%S")
        end = datetime.strptime(last_ts, "%Y-%m-%d %H:%M:%S")
        delta = end - start
        hours, rem = divmod(int(delta.total_seconds()), 3600)
        minutes, seconds = divmod(rem, 60)
        if hours:
            return f"{hours}h{minutes}m{seconds}s"
        if minutes:
            return f"{minutes}m{seconds}s"
        return f"{seconds}s"
    except ValueError:
        return None
