from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass
from typing import Optional

import httpx

logger = logging.getLogger(__name__)

# Feishu bot messages are limited to ~30KB; keep a safety margin.
MAX_FEISHU_TEXT_BYTES = 28_000

HEADER_COLORS = frozenset(
    {"blue", "wathet", "turquoise", "green", "yellow", "orange", "red", "carmine", "violet", "purple", "indigo", "grey"}
)


@dataclass
class NotifyMessage:
    title: str
    markdown: str
    header_color: str = "blue"


def truncate_feishu_text(text: str, max_bytes: int = MAX_FEISHU_TEXT_BYTES) -> str:
    encoded = text.encode("utf-8")
    if len(encoded) <= max_bytes:
        return text
    suffix = "\n\n...(消息过长已截断)"
    suffix_bytes = suffix.encode("utf-8")
    budget = max(0, max_bytes - len(suffix_bytes))
    truncated = encoded[:budget].decode("utf-8", errors="ignore")
    return truncated.rstrip() + suffix


def _build_interactive_card(message: NotifyMessage) -> dict:
    header_color = message.header_color if message.header_color in HEADER_COLORS else "blue"
    return {
        "msg_type": "interactive",
        "card": {
            "header": {
                "title": {"tag": "plain_text", "content": message.title[:200]},
                "template": header_color,
            },
            "elements": [
                {
                    "tag": "div",
                    "text": {"tag": "lark_md", "content": truncate_feishu_text(message.markdown)},
                }
            ],
        },
    }


def send_feishu_markdown(
    webhook_url: str,
    message: NotifyMessage,
    dry_run: bool = False,
) -> bool:
    if dry_run:
        logger.info(
            "DRY RUN webhook markdown:\nTitle: %s\nColor: %s\n%s",
            message.title,
            message.header_color,
            message.markdown,
        )
        return True
    if not webhook_url:
        logger.error("Webhook URL is empty")
        return False
    payload = _build_interactive_card(message)
    for attempt in range(2):
        try:
            with httpx.Client(timeout=30.0) as client:
                resp = client.post(
                    webhook_url,
                    headers={"Content-Type": "application/json"},
                    content=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                )
                resp.raise_for_status()
                data = resp.json()
                if isinstance(data, dict) and data.get("code") not in (None, 0):
                    logger.error("Feishu webhook error: %s", data)
                    continue
                return True
        except httpx.HTTPError as exc:
            logger.warning("Webhook attempt %d failed: %s", attempt + 1, exc)
            time.sleep(1)
    return False


def send_feishu_text(webhook_url: str, text: str, dry_run: bool = False) -> bool:
    """Backward-compatible plain-text sender; wraps content as markdown card."""
    lines = text.split("\n", 1)
    title = lines[0][:200] if lines else "通知"
    body = lines[1] if len(lines) > 1 else text
    return send_feishu_markdown(
        webhook_url,
        NotifyMessage(title=title, markdown=body.strip() or text, header_color="blue"),
        dry_run=dry_run,
    )
