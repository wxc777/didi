#!/usr/bin/env python3
"""Batch publish local markdown files to a Cooper knowledge base."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent


def main() -> int:
    parser = argparse.ArgumentParser(
        description="批量将目录下的 .md 文件发布到 Cooper 知识库"
    )
    parser.add_argument("--dir", required=True, help="本地目录")
    parser.add_argument("--kb", required=True, help="知识库名称或 ID")
    parser.add_argument(
        "--parent-id",
        default="0",
        help="父页面 ID",
    )
    parser.add_argument(
        "--glob",
        default="**/*.md",
        help="文件匹配模式，默认 **/*.md",
    )
    parser.add_argument(
        "--no-publish",
        action="store_true",
        help="仅创建草稿",
    )
    args = parser.parse_args()

    root = Path(args.dir).expanduser().resolve()
    if not root.is_dir():
        print(f"目录不存在: {root}", file=sys.stderr)
        return 1

    files = sorted(root.glob(args.glob))
    if not files:
        print(f"未找到匹配文件: {root}/{args.glob}", file=sys.stderr)
        return 1

    results = []
    publish_script = SCRIPT_DIR / "publish_kb_page.py"
    for file_path in files:
        cmd = [
            sys.executable,
            str(publish_script),
            "--file",
            str(file_path),
            "--kb",
            args.kb,
            "--parent-id",
            args.parent_id,
        ]
        if args.no_publish:
            cmd.append("--no-publish")
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            results.append(
                {
                    "file": str(file_path),
                    "success": False,
                    "error": proc.stderr or proc.stdout,
                }
            )
        else:
            results.append(json.loads(proc.stdout))

    summary = {
        "total": len(files),
        "success": sum(1 for r in results if r.get("success")),
        "results": results,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if summary["success"] == summary["total"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
