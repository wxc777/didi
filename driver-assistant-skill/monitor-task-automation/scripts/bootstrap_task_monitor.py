#!/usr/bin/env python3
"""Create or validate a task_monitor project in a target workspace."""

from __future__ import annotations

import argparse
import fnmatch
import shutil
import sys
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[1]
TEMPLATE_DIR = SKILL_ROOT / "assets" / "task_monitor"
REQUIRED_FILES = (
    "pyproject.toml",
    "src/task_monitor/cli.py",
    "config/task-profiles.yaml",
    "config/default.yaml.example",
)
IGNORE_NAMES = {
    "__pycache__",
    ".pytest_cache",
    "runs",
    "dist",
    "build",
}
IGNORE_PATTERNS = (
    "*.pyc",
    "*.pyo",
    "*.egg-info",
    "default.yaml",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Ensure <workspace>/task_monitor exists and is runnable."
    )
    parser.add_argument(
        "--workspace-root",
        required=True,
        help="Target workspace root that should contain task_monitor/.",
    )
    return parser.parse_args()


def copy_ignore(_dir: str, names: list[str]) -> set[str]:
    ignored: set[str] = set()
    for name in names:
        if name in IGNORE_NAMES or any(fnmatch.fnmatch(name, pat) for pat in IGNORE_PATTERNS):
            ignored.add(name)
    return ignored


def validate_template() -> None:
    if not TEMPLATE_DIR.is_dir():
        raise SystemExit(f"Template directory not found: {TEMPLATE_DIR}")
    missing = [rel for rel in REQUIRED_FILES if not (TEMPLATE_DIR / rel).is_file()]
    if missing:
        raise SystemExit(f"Template is incomplete: missing {', '.join(missing)}")


def validate_project(project_dir: Path) -> None:
    missing = [rel for rel in REQUIRED_FILES[:-1] if not (project_dir / rel).is_file()]
    if missing:
        raise SystemExit(
            f"Existing task_monitor is incomplete: missing {', '.join(missing)}"
        )

    pyproject = project_dir / "pyproject.toml"
    text = pyproject.read_text(encoding="utf-8")
    if 'name = "task-monitor"' not in text and "name = 'task-monitor'" not in text:
        raise SystemExit(
            f"Existing {pyproject} does not look like the task-monitor project."
        )


def ensure_runtime_files(project_dir: Path) -> bool:
    runs_dir = project_dir / "runs"
    runs_dir.mkdir(parents=True, exist_ok=True)

    created_default = False
    default_yaml = project_dir / "config" / "default.yaml"
    default_example = project_dir / "config" / "default.yaml.example"
    if not default_yaml.exists():
        if not default_example.is_file():
            raise SystemExit(f"Cannot create default.yaml; missing {default_example}")
        shutil.copy2(default_example, default_yaml)
        print(f"created {default_yaml}")
        created_default = True
    return created_default


def main() -> int:
    args = parse_args()
    validate_template()

    workspace_root = Path(args.workspace_root).expanduser().resolve()
    if not workspace_root.is_dir():
        raise SystemExit(f"Workspace root does not exist: {workspace_root}")

    project_dir = workspace_root / "task_monitor"
    if project_dir.exists():
        if not project_dir.is_dir():
            raise SystemExit(f"{project_dir} exists but is not a directory.")
        if not (project_dir / "pyproject.toml").is_file():
            raise SystemExit(
                f"{project_dir} exists but is not a task_monitor project; stop to avoid overwrite."
            )
        validate_project(project_dir)
        created_default = ensure_runtime_files(project_dir)
        print(f"task_monitor already exists: {project_dir}")
        if created_default:
            print("NEEDS_CONFIG: edit task_monitor/config/default.yaml or set job webhook_url before live notifications.")
        return 0

    shutil.copytree(TEMPLATE_DIR, project_dir, ignore=copy_ignore)
    validate_project(project_dir)
    ensure_runtime_files(project_dir)
    print(f"created task_monitor project: {project_dir}")
    print("NEEDS_CONFIG: edit task_monitor/config/default.yaml or set job webhook_url before live notifications.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
