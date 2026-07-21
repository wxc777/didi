from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

from task_monitor.profiles import TaskProfile

ERROR_LINE_RE = re.compile(r"\b(ERROR|CRITICAL)\b|\[ERROR\]", re.IGNORECASE)
WARNING_LINE_RE = re.compile(r"\bWARNING\b|\[WARNING\]", re.IGNORECASE)
TRACEBACK_START = "Traceback (most recent call last)"


@dataclass
class IssueSummary:
    error_count: int = 0
    warning_count: int = 0
    error_samples: List[str] = field(default_factory=list)
    warning_samples: List[str] = field(default_factory=list)
    traceback_excerpt: Optional[str] = None
    pattern_counts: Dict[str, int] = field(default_factory=dict)


def _normalize_message(line: str) -> str:
    line = TIMESTAMP_RE.sub("", line).strip()
    line = re.sub(r"\s+", " ", line)
    return line[:240]


TIMESTAMP_RE = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\s+\w+\s+")


def _is_allowlisted(line: str, allowlist: List[str]) -> bool:
    lower = line.lower()
    return any(token.lower() in lower for token in allowlist if token)


def scan_log_issues(log_path: Path, profile: TaskProfile, max_samples: int = 10) -> IssueSummary:
    summary = IssueSummary()
    if not log_path.exists():
        return summary

    seen_errors: set[str] = set()
    seen_warnings: set[str] = set()
    traceback_lines: List[str] = []
    in_traceback = False

    with log_path.open("r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            stripped = line.rstrip("\n")

            if TRACEBACK_START in stripped:
                in_traceback = True
                traceback_lines = [stripped]
                continue
            if in_traceback:
                traceback_lines.append(stripped)
                if stripped and not stripped.startswith(" ") and len(traceback_lines) > 2:
                    in_traceback = False
                continue

            for spec in profile.issue_patterns:
                pattern = spec.get("pattern", "")
                label = spec.get("label") or pattern
                if pattern and pattern in stripped:
                    summary.pattern_counts[label] = summary.pattern_counts.get(label, 0) + 1

            if ERROR_LINE_RE.search(stripped):
                summary.error_count += 1
                norm = _normalize_message(stripped)
                if norm and norm not in seen_errors and len(summary.error_samples) < max_samples:
                    seen_errors.add(norm)
                    summary.error_samples.append(norm)
            elif WARNING_LINE_RE.search(stripped):
                if _is_allowlisted(stripped, profile.warning_allowlist):
                    continue
                summary.warning_count += 1
                norm = _normalize_message(stripped)
                if norm and norm not in seen_warnings and len(summary.warning_samples) < max_samples:
                    seen_warnings.add(norm)
                    summary.warning_samples.append(norm)

    if traceback_lines:
        summary.traceback_excerpt = "\n".join(traceback_lines[-20:])

    return summary
