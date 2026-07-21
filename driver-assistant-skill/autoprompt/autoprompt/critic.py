# -*- coding: utf-8 -*-
"""critic 结果：解析 LLM JSON、归一化新旧字段、计算 final_score_10。"""

from __future__ import annotations

import json
import re
from typing import Any


def is_legacy_critic_block(critic: dict | None) -> bool:
    if not critic or not isinstance(critic, dict):
        return True
    return "score_tools" not in critic


def format_pass(critic: dict | None) -> bool:
    if not critic or not isinstance(critic, dict):
        return False
    sf = _safe_int(critic.get("score_format"), default=-1)
    if is_legacy_critic_block(critic):
        return sf == 1
    return sf in (1, 2)


def _safe_int(v: Any, *, default: int = 0) -> int:
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


def tools_score_10(critic: dict | None) -> int:
    if not critic or not isinstance(critic, dict):
        return 0
    if is_legacy_critic_block(critic):
        sc = _safe_int(critic.get("score_content"), default=0)
        sf = _safe_int(critic.get("score_format"), default=0)
        return 10 if (sf == 1 and sc == 1) else (5 if (sf == 1 or sc == 1) else 0)
    return max(0, min(10, _safe_int(critic.get("score_tools"), default=0)))


def content_score_10(critic: dict | None) -> int:
    if not critic or not isinstance(critic, dict):
        return 0
    sc = critic.get("score_content")
    if is_legacy_critic_block(critic):
        return 10 if _safe_int(sc, default=0) == 1 else 0
    return max(0, min(10, _safe_int(sc, default=0)))


def compute_final_score_10(critic: dict | None) -> float:
    if not critic or not isinstance(critic, dict):
        return 0.0
    st = tools_score_10(critic)
    sc = content_score_10(critic)
    base = 0.6 * st + 0.4 * sc
    mult = 1.0 if format_pass(critic) else 0.2
    return round(max(0.0, min(10.0, base * mult)), 2)


def parse_critic_llm_json(response_text: str) -> dict[str, Any]:
    """从模型输出中解析 critic JSON；失败则返回全 0 与空 reason。"""
    empty = {
        "score_format": 0,
        "score_tools": 0,
        "score_content": 0,
        "reason_format": "",
        "reason_tools": "",
        "reason_content": "",
    }
    if not response_text or not str(response_text).strip():
        return dict(empty)
    cleaned = re.sub(r"^```json\s*", "", response_text.strip())
    cleaned = re.sub(r"\s*```$", "", cleaned).strip()
    cleaned = re.sub(r"```json\s*", "", cleaned)
    cleaned = re.sub(r"```", "", cleaned).strip()
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        m = re.search(r"\{[\s\S]*\}\s*$", cleaned)
        if not m:
            return dict(empty)
        try:
            data = json.loads(m.group(0))
        except json.JSONDecodeError:
            return dict(empty)
    if not isinstance(data, dict):
        return dict(empty)

    sf0 = _safe_int(data.get("score_format"), default=0)
    sc0 = _safe_int(data.get("score_content"), default=0) if data.get("score_content") is not None else 0
    st_raw = data.get("score_tools")

    if st_raw is None:
        if sc0 <= 1 and sf0 <= 1:
            st = 10 if (sf0 == 1 and sc0 == 1) else (5 if (sf0 == 1 or sc0 == 1) else 0)
            sc = 10 if sc0 == 1 else 0
            sf = 1 if sf0 == 1 else 0
        else:
            sc = max(0, min(10, sc0))
            st = max(0, min(10, sc0))
            sf = 1 if sf0 in (1, 2) else 0
    else:
        st = max(0, min(10, _safe_int(st_raw, default=0)))
        sc = max(0, min(10, sc0))
        sf = 1 if sf0 in (1, 2) else 0

    return {
        "score_format": sf,
        "score_tools": st,
        "score_content": sc,
        "reason_format": str(data.get("reason_format", "") or ""),
        "reason_tools": str(data.get("reason_tools", "") or ""),
        "reason_content": str(data.get("reason_content", "") or ""),
    }


def enrich_critic_for_storage(parsed: dict[str, Any]) -> dict[str, Any]:
    """写入 jsonl 用的 critic 块（含 final_score_10）。"""
    out = dict(parsed)
    out["final_score_10"] = compute_final_score_10(out)
    out["critic_schema"] = "v2_tools"
    return out


def ensure_critic_shape(critic: dict[str, Any] | None) -> dict[str, Any]:
    """补全/归一化 critic 字段，保证三维度与 reason 不因异常输出丢失（不注入 score_tools 以免破坏 legacy 判定）。"""
    out = dict(critic) if isinstance(critic, dict) else {}
    out.setdefault("reason_format", "")
    out.setdefault("reason_tools", "")
    out.setdefault("reason_content", "")
    if not isinstance(out.get("reason_format"), str):
        out["reason_format"] = str(out.get("reason_format", "") or "")
    if not isinstance(out.get("reason_tools"), str):
        out["reason_tools"] = str(out.get("reason_tools", "") or "")
    if not isinstance(out.get("reason_content"), str):
        out["reason_content"] = str(out.get("reason_content", "") or "")

    if "score_format" not in out or out["score_format"] is None:
        out["score_format"] = 0
    else:
        sf = _safe_int(out.get("score_format"), default=0)
        out["score_format"] = max(0, min(2, sf))

    if "score_tools" in out and out["score_tools"] is not None:
        out["score_tools"] = max(0, min(10, _safe_int(out.get("score_tools"), default=0)))
    if "score_content" in out and out["score_content"] is not None:
        out["score_content"] = max(0, min(10, _safe_int(out.get("score_content"), default=0)))

    out["final_score_10"] = compute_final_score_10(out)
    out.setdefault("critic_schema", "v2_tools")
    return out


def passed_by_final(critic: dict | None, *, threshold: float = 6.0) -> bool:
    return compute_final_score_10(critic) >= threshold
