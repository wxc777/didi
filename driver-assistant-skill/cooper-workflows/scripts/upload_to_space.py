#!/usr/bin/env python3
"""Upload a local file to a Cooper space (personal or team)."""

from __future__ import annotations

import argparse
import base64
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from cooper_helper import mcporter_call, resolve_space


def main() -> int:
    parser = argparse.ArgumentParser(
        description="上传本地文件到 Cooper 空间"
    )
    parser.add_argument("--file", required=True, help="本地文件路径")
    parser.add_argument(
        "--space",
        default="0",
        help="空间 ID 或名称；0 表示个人空间",
    )
    parser.add_argument(
        "--parent-id",
        default="0",
        help="目标目录 resourceId，根目录为 0",
    )
    parser.add_argument(
        "--folder",
        help="若指定，先在 parent-id 下创建该文件夹再上传",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="只校验参数，不实际上传",
    )
    args = parser.parse_args()

    file_path = Path(args.file).expanduser().resolve()
    if not file_path.exists():
        print(f"文件不存在: {file_path}", file=sys.stderr)
        return 1

    space_id = resolve_space(args.space)
    parent_id = args.parent_id

    if args.folder:
        folder_result = mcporter_call(
            "createCooperDirectory",
            {
                "spaceId": space_id,
                "name": args.folder,
                "parentId": parent_id,
            },
        )
        parent_id = str(
            folder_result.get("resourceId")
            or folder_result.get("directoryId")
            or folder_result.get("id", parent_id)
        )

    file_b64 = base64.b64encode(file_path.read_bytes()).decode("ascii")

    if args.dry_run:
        print(
            json.dumps(
                {
                    "dry_run": True,
                    "file": str(file_path),
                    "space_id": space_id,
                    "parent_id": parent_id,
                    "file_name": file_path.name,
                    "size_bytes": file_path.stat().st_size,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    upload_args = {
        "spaceId": space_id,
        "parentId": parent_id,
        "fileName": file_path.name,
        "fileContentBase64": file_b64,
    }
    result = mcporter_call("uploadFileToCooperSpace", upload_args)
    output = {
        "success": True,
        "file": str(file_path),
        "space_id": space_id,
        "parent_id": parent_id,
        "result": result,
    }
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
