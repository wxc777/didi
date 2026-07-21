#!/usr/bin/env python3
"""Shared helpers for Cooper workflow scripts."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

MCP_CONFIG = Path.home() / ".mcporter" / "mcporter.json"
EXPECTED_URL = "http://127.0.0.1:28582/v1/hub/cooper_mcp"
MIN_AUTH_LEN = 100


def load_config() -> dict[str, Any]:
    if not MCP_CONFIG.exists():
        raise RuntimeError(f"未找到 mcporter 配置: {MCP_CONFIG}")
    return json.loads(MCP_CONFIG.read_text(encoding="utf-8"))


def check_mcporter_config() -> None:
    """Validate Cooper MCP config before any API call."""
    cfg = load_config()
    cooper = cfg.get("mcpServers", {}).get("Cooper", {})
    url = cooper.get("baseUrl") or cooper.get("url", "")
    if url != EXPECTED_URL:
        raise RuntimeError(
            f"Cooper baseUrl 不正确: {url!r}，应为 {EXPECTED_URL}"
        )
    auth = cooper.get("headers", {}).get("Authorization", "")
    if len(auth) < MIN_AUTH_LEN:
        raise RuntimeError(
            "Cooper API-KEY 无效（Authorization 长度不足）。"
            "请访问 https://mcphub.intra.xiaojukeji.com/ 重新获取，"
            "填入 ~/.mcporter/mcporter.json 的 Authorization 字段（Bearer 前缀）。"
        )


def mcporter_call(tool: str, args: dict[str, Any]) -> Any:
    check_mcporter_config()
    cmd = [
        "mcporter",
        "call",
        f"Cooper.{tool}",
        "--args",
        json.dumps(args, ensure_ascii=False),
        "--output",
        "json",
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(
            f"Cooper.{tool} 调用失败:\n{result.stderr or result.stdout}"
        )
    stdout = result.stdout.strip()
    if not stdout:
        return {}
    return json.loads(stdout)


def mcporter_call_kv(tool: str, **kwargs: Any) -> Any:
    check_mcporter_config()
    cmd = ["mcporter", "call", f"Cooper.{tool}", "--output", "json"]
    for key, value in kwargs.items():
        cmd.append(f"{key}={value}")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(
            f"Cooper.{tool} 调用失败:\n{result.stderr or result.stdout}"
        )
    stdout = result.stdout.strip()
    if not stdout:
        return {}
    return json.loads(stdout)


def resolve_knowledge_base(name_or_id: str) -> dict[str, Any]:
    if name_or_id.isdigit():
        return {"id": name_or_id, "name": name_or_id}

    resp = mcporter_call_kv("listKnowledgeBases", ownType=0)
    items = resp.get("data", resp) if isinstance(resp, dict) else resp
    if not isinstance(items, list):
        raise RuntimeError(f"无法解析知识库列表: {resp}")

    exact = [kb for kb in items if kb.get("name") == name_or_id]
    if len(exact) == 1:
        return exact[0]

    partial = [kb for kb in items if name_or_id in kb.get("name", "")]
    if len(partial) == 1:
        return partial[0]
    if len(partial) > 1:
        names = ", ".join(kb["name"] for kb in partial)
        raise RuntimeError(f"知识库名称不唯一，匹配到多个: {names}")

    raise RuntimeError(f"未找到知识库: {name_or_id}")


def resolve_space(name_or_id: str) -> str:
    if name_or_id == "0" or name_or_id.isdigit():
        return name_or_id

    for own_type in (1, 2):
        resp = mcporter_call_kv("listCooperSpaces", type=own_type)
        items = resp.get("data", resp) if isinstance(resp, dict) else resp
        if not isinstance(items, list):
            continue
        exact = [s for s in items if s.get("spaceName") == name_or_id]
        if len(exact) == 1:
            return str(exact[0]["spaceId"])
        partial = [s for s in items if name_or_id in s.get("spaceName", "")]
        if len(partial) == 1:
            return str(partial[0]["spaceId"])
        if len(partial) > 1:
            names = ", ".join(s["spaceName"] for s in partial)
            raise RuntimeError(f"空间名称不唯一: {names}")

    raise RuntimeError(f"未找到团队空间: {name_or_id}（个人空间请传 0）")


def read_text_file(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in {".md", ".markdown", ".txt", ".json", ".yaml", ".yml"}:
        return path.read_text(encoding="utf-8")
    raise ValueError(f"不支持的文本格式: {suffix}，请使用 upload_to_space.py 上传二进制文件")


def title_from_path(path: Path, title: str | None) -> str:
    if title:
        return title
    name = path.stem
    return name
