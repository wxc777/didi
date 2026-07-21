"""评估插件 LLM 与提示词配置。"""

from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from autoprompt.llm import LLMRequest

MODULE_DIR = Path(__file__).resolve().parent

LLM_BASE_URL = os.environ.get("LLM_BASE_URL", "http://10.93.161.16:8001/v1")
LLM_API_KEY = os.environ.get("LLM_API_KEY", "mpt-llm")
LLM_MODEL_NAME = os.environ.get("LLM_MODEL_NAME", "deepseek-v4flash")

GENERATION_TEMPERATURE = float(os.environ.get("LLM_TEMPERATURE", "0.3"))
GENERATION_MAX_TOKENS = int(os.environ.get("ANSWER_MAX_TOKENS", "133840"))
EVAL_TEMPERATURE = 0.0
EVAL_MAX_TOKENS = int(os.environ.get("EVAL_MAX_TOKENS", "16384"))

LLM_OPTIONS = {
    "deepseek": {
        "base_url": "http://10.93.161.16:8001/v1",
        "api_key": "mpt-llm",
        "model_name": "deepseek-v4flash",
    }
}

SAVE_STEP = 10
EVAL_SYSTEM_PROMPT_PATH = MODULE_DIR / "prompts" / "critic_system.txt"
RULE_CONTEXT_PROMPT_PATH = MODULE_DIR / "prompts" / "rule_context.txt"


def resolve_llm(model_key: Optional[str] = None) -> "LLMRequest":
    from autoprompt.llm import LLMRequest

    key = (model_key or "").strip() or None
    if key:
        if key not in LLM_OPTIONS:
            raise ValueError(f"unknown model {key!r}，可选: {sorted(LLM_OPTIONS)}")
        cfg = LLM_OPTIONS[key]
        return LLMRequest(model_name=cfg["model_name"], model_api=cfg["api_key"], model_url=cfg["base_url"])
    return LLMRequest(model_name=LLM_MODEL_NAME, model_api=LLM_API_KEY, model_url=LLM_BASE_URL)
