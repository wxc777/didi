from __future__ import annotations

import json
from typing import Optional

import httpx

from task_monitor.config_loader import LLMConfig


def _chat_completions_url(api_url: str) -> str:
    base = api_url.rstrip("/")
    if base.endswith("/chat/completions"):
        return base
    return f"{base}/chat/completions"


def call_llm(
    llm: LLMConfig,
    system_prompt: str,
    user_prompt: str,
) -> Optional[str]:
    if not llm.api_url or not llm.model:
        return None
    payload = {
        "model": llm.model,
        "temperature": llm.temperature,
        "max_tokens": llm.max_tokens,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }
    headers = {"Content-Type": "application/json"}
    if llm.api_key:
        headers["Authorization"] = f"Bearer {llm.api_key}"
    try:
        with httpx.Client(timeout=llm.timeout) as client:
            resp = client.post(
                _chat_completions_url(llm.api_url),
                headers=headers,
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()
            choices = data.get("choices") or []
            if not choices:
                return None
            message = choices[0].get("message") or {}
            content = message.get("content")
            return str(content).strip() if content else None
    except (httpx.HTTPError, json.JSONDecodeError, KeyError, TypeError):
        return None
