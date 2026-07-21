from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from task_monitor.config_loader import (
    DEFAULT_CONFIG_PATH,
    load_app_config,
    load_job_config,
    monitor_pid_path,
)
from task_monitor.monitor import TaskMonitor
from task_monitor.config_loader import job_state_path
from task_monitor.state import load_state, stop_monitor, write_monitor_pid


def _configure_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )


def cmd_start(args: argparse.Namespace) -> int:
    app = load_app_config(Path(args.app_config) if args.app_config else None)
    job_path = Path(args.config).resolve()
    job = load_job_config(job_path)
    if job.poll_interval_seconds <= 0:
        job.poll_interval_seconds = app.defaults.poll_interval_seconds

    pid_path = monitor_pid_path(job_path)
    if pid_path.exists():
        existing = pid_path.read_text(encoding="utf-8").strip()
        print(f"Monitor already running with PID {existing}. Use stop first.")
        return 1

    monitor = TaskMonitor(
        app=app,
        job=job,
        job_config_path=job_path,
        dry_run_notify=args.dry_run_notify,
        use_llm=not args.no_llm,
        run_once=args.once,
    )

    if args.foreground:
        write_monitor_pid(pid_path)
        try:
            return monitor.run()
        finally:
            pid_path.unlink(missing_ok=True)
    else:
        import os

        pid = os.fork()
        if pid > 0:
            print(f"Started monitor PID {pid} for job {job.name}")
            print(f"Config: {job_path}")
            print(f"Status: task-monitor status --config {job_path}")
            print(f"Stop: task-monitor stop --config {job_path}")
            return 0
        os.setsid()
        write_monitor_pid(pid_path)
        try:
            raise SystemExit(monitor.run())
        finally:
            pid_path.unlink(missing_ok=True)


def cmd_status(args: argparse.Namespace) -> int:
    job_path = Path(args.config).resolve()
    job = load_job_config(job_path)
    state = load_state(job_state_path(job_path))
    pid_path = monitor_pid_path(job_path)
    monitor_pid = pid_path.read_text(encoding="utf-8").strip() if pid_path.exists() else "not running"
    print(f"Job: {job.name}")
    print(f"Log: {job.log_path}")
    print(f"Monitor PID: {monitor_pid}")
    print(f"Poll interval: {job.poll_interval_seconds}s")
    print(f"Notify each poll: {job.notify_each_poll}")
    if state:
        print(f"Poll count: {state.poll_count}")
        print(f"Last poll: {state.last_poll_at}")
        print(f"Notified: {state.notified}")
        print(f"Terminal status: {state.terminal_status}")
    else:
        print("State: (none)")
    return 0


def cmd_stop(args: argparse.Namespace) -> int:
    job_path = Path(args.config).resolve()
    pid_path = monitor_pid_path(job_path)
    if stop_monitor(pid_path):
        print("Monitor stopped.")
        return 0
    print("No running monitor found.")
    return 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="task-monitor")
    parser.add_argument("-v", "--verbose", action="store_true")
    sub = parser.add_subparsers(dest="command", required=True)

    start = sub.add_parser("start", help="Start monitoring a job")
    start.add_argument("--config", required=True, help="Path to job yaml")
    start.add_argument("--app-config", help=f"App config (default {DEFAULT_CONFIG_PATH})")
    start.add_argument("--foreground", action="store_true", help="Run in foreground")
    start.add_argument("--once", action="store_true", help="Poll once then exit if still running")
    start.add_argument("--dry-run-notify", action="store_true", help="Print webhook instead of sending")
    start.add_argument("--no-llm", action="store_true", help="Use template reports only")
    start.set_defaults(func=cmd_start)

    status = sub.add_parser("status", help="Show monitor status")
    status.add_argument("--config", required=True)
    status.set_defaults(func=cmd_status)

    stop = sub.add_parser("stop", help="Stop monitor process")
    stop.add_argument("--config", required=True)
    stop.set_defaults(func=cmd_stop)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    _configure_logging(args.verbose)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
