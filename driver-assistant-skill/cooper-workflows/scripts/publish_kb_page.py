#!/usr/bin/env python3
"""Publish a local markdown/text file to a Cooper knowledge base."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from cooper_helper import (
    mcporter_call,
    mcporter_call_kv,
    read_text_file,
    resolve_knowledge_base,
    title_from_path,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="将本地文档发布到 Cooper 知识库"
    )
    parser.add_argument("--file", required=True, help="本地文件路径（.md/.txt 等）")
    parser.add_argument(
        "--kb",
        required=True,
        help="知识库名称或 ID，如「司机助手-项目空间」",
    )
    parser.add_argument("--title", help="页面标题，默认取文件名")
    parser.add_argument(
        "--parent-id",
        default="0",
        help="父页面 ID，根目录为 0",
    )
    parser.add_argument(
        "--no-publish",
        action="store_true",
        help="仅创建草稿，不发布",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="只校验参数，不实际创建",
    )
    args = parser.parse_args()

    file_path = Path(args.file).expanduser().resolve()
    if not file_path.exists():
        print(f"文件不存在: {file_path}", file=sys.stderr)
        return 1

    kb = resolve_knowledge_base(args.kb)
    kb_id = str(kb["id"])
    title = title_from_path(file_path, args.title)
    content = read_text_file(file_path)

    if args.dry_run:
        print(
            json.dumps(
                {
                    "dry_run": True,
                    "file": str(file_path),
                    "kb_id": kb_id,
                    "kb_name": kb.get("name"),
                    "title": title,
                    "parent_id": args.parent_id,
                    "content_length": len(content),
                    "publish": not args.no_publish,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    create_args = {
        "spaceId": kb_id,
        "name": title,
        "parentId": args.parent_id,
        "content": content,
        "contentType": "markdown",
    }
    result = mcporter_call("createKnowledgePage", create_args)
    page_id = str(result.get("resourceId", ""))
    if not page_id:
        print(f"创建失败: {result}", file=sys.stderr)
        return 1

    publish_msg = "未发布（草稿）"
    if not args.no_publish:
        publish_result = mcporter_call_kv("publishKnowledgePage", pageId=page_id)
        publish_msg = (
            publish_result
            if isinstance(publish_result, str)
            else publish_result.get("message", "已发布")
        )

    kb_id_for_url = kb_id
    edit_url = result.get("url") or (
        f"https://cooper.didichuxing.com/knowledge/{kb_id_for_url}/{page_id}/edit"
    )

    output = {
        "success": True,
        "page_id": page_id,
        "title": title,
        "kb_id": kb_id,
        "kb_name": kb.get("name"),
        "edit_url": edit_url,
        "publish_status": publish_msg,
    }
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
