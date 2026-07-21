from __future__ import annotations

import json
import os
import signal
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional


@dataclass
class MonitorState:
    job_name: str
    started_at: str
    last_poll_at: Optional[str] = None
    poll_count: int = 0
    last_log_line_count: int = 0
    notified: bool = False
    terminal_status: Optional[str] = None
    last_progress_hash: Optional[str] = None
    extra: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MonitorState":
        return cls(
            job_name=str(data.get("job_name", "")),
            started_at=str(data.get("started_at", "")),
            last_poll_at=data.get("last_poll_at"),
            poll_count=int(data.get("poll_count", 0)),
            last_log_line_count=int(data.get("last_log_line_count", 0)),
            notified=bool(data.get("notified", False)),
            terminal_status=data.get("terminal_status"),
            last_progress_hash=data.get("last_progress_hash"),
            extra=dict(data.get("extra") or {}),
        )


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def load_state(path: Path) -> Optional[MonitorState]:
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return MonitorState.from_dict(data)


def save_state(path: Path, state: MonitorState) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(state.to_dict(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def read_pid(pid_path: Optional[Path]) -> Optional[int]:
    if pid_path is None or not pid_path.exists():
        return None
    try:
        return int(pid_path.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return None


def is_process_alive(pid: Optional[int]) -> Optional[bool]:
    if pid is None:
        return None
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False


def write_monitor_pid(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(str(os.getpid()) + "\n", encoding="utf-8")


def stop_monitor(path: Path) -> bool:
    if not path.exists():
        return False
    try:
        pid = int(path.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        path.unlink(missing_ok=True)
        return False
    try:
        os.kill(pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    path.unlink(missing_ok=True)
    return True
