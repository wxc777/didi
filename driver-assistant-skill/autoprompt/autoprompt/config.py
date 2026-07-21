"""加载 autoprompt 独立配置 config.yaml。"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any, Optional

import yaml

if TYPE_CHECKING:
    from autoprompt.llm import LLMRequest

MODULE_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODULE_DIR.parent
DEFAULT_CONFIG_PATH = REPO_ROOT / "config.yaml"

FALLBACK_BADCASE_THRESHOLD = 6.0

_RUN_DEFAULTS = {
    "max_rounds": 5,
    "badcase_pass_rate": 0.5,
    "badcases_threshold": "auto",
    "workers": 4,
    "max_cases": 0,
    "badcase_threshold": 6.0,
}


def default_config_path() -> Path:
    return DEFAULT_CONFIG_PATH.resolve()


def load_config(path: Optional[Path | str] = None) -> dict:
    cfg_path = Path(path) if path else DEFAULT_CONFIG_PATH
    if not cfg_path.is_file():
        raise FileNotFoundError(f"autoprompt 配置文件不存在: {cfg_path}")
    data = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{cfg_path}: 根节点须为 YAML 映射")
    return data


def resolve_repo_path(path_str: Optional[str], *, default: Optional[Path] = None) -> Path:
    if not path_str or not str(path_str).strip():
        if default is None:
            raise ValueError("path 未指定且无默认值")
        return default.resolve()
    p = Path(str(path_str).strip())
    return p.resolve() if p.is_absolute() else (REPO_ROOT / p).resolve()


def run_section(cfg: dict) -> dict:
    raw = cfg.get("run")
    out = dict(_RUN_DEFAULTS)
    if isinstance(raw, dict):
        for key, val in raw.items():
            if val is not None:
                out[key] = val
    return out


def llm_section(cfg: dict) -> dict:
    llm = cfg.get("llm")
    return llm if isinstance(llm, dict) else {}


def llm_model_key(cfg: dict) -> str:
    return str(llm_section(cfg).get("model_key") or "deepseek").strip() or "deepseek"


def llm_max_tokens(cfg: dict) -> int:
    return int(llm_section(cfg).get("max_tokens") or 133840)


def llm_temperature(cfg: dict) -> float:
    return float(llm_section(cfg).get("temperature") or 0.3)


def llm_enable_thinking(cfg: dict) -> bool:
    val = llm_section(cfg).get("enable_thinking")
    if val is None:
        return True
    return bool(val)


def badcase_threshold(cfg: dict) -> float:
    return float(run_section(cfg).get("badcase_threshold") or 6.0)


def resolve_data_source_path(cfg: dict, cli_path: Optional[str] = None) -> str:
    if cli_path and str(cli_path).strip():
        return str(resolve_repo_path(cli_path))
    run = run_section(cfg)
    ds = run.get("data_source")
    if isinstance(ds, str) and ds.strip():
        return str(resolve_repo_path(ds))
    raise ValueError("config.yaml run.data_source 未配置")


def resolve_system_prompt_path(cfg: dict, cli_path: Optional[str] = None) -> Path:
    if cli_path and str(cli_path).strip():
        p = Path(str(cli_path).strip())
        if p.is_absolute():
            return p.resolve()
        candidate = (REPO_ROOT / p).resolve()
        if candidate.is_file():
            return candidate
        return resolve_repo_path(cli_path)
    run = run_section(cfg)
    sp = run.get("system_prompt_path")
    if isinstance(sp, str) and sp.strip():
        return resolve_repo_path(sp)
    raise ValueError("config.yaml run.system_prompt_path 未配置")


def resolve_autoprompt_llm(cfg: dict) -> "LLMRequest":
    from autoprompt.llm import LLMRequest

    llm = llm_section(cfg)
    key = llm_model_key(cfg)
    models = llm.get("models")
    if not isinstance(models, dict) or key not in models:
        raise ValueError(
            f"config.yaml llm.models 缺少 {key!r}；"
            f"可选: {sorted(models) if isinstance(models, dict) else []}"
        )
    m = models[key]
    if not isinstance(m, dict):
        raise ValueError(f"llm.models.{key} 须为映射")
    return LLMRequest(
        model_name=str(m["model_name"]),
        model_api=str(m["api_key"]),
        model_url=str(m["base_url"]),
    )


def _set_if_empty(args: Any, attr: str, value: Any) -> None:
    if value is None:
        return
    cur = getattr(args, attr, None)
    if cur is None or cur == "":
        setattr(args, attr, value)


def apply_config_to_args(args: Any, cfg: dict) -> None:
    """用 config.yaml 填充 CLI 未显式传入的项。"""
    baseline = cfg.get("baseline") or {}
    run = run_section(cfg)

    if isinstance(baseline, dict):
        _set_if_empty(args, "eval_jsonl", baseline.get("eval_jsonl"))
        _set_if_empty(args, "eval_schema", baseline.get("eval_schema"))

    for attr, key in (
        ("data_source", "data_source"),
        ("system_prompt", "system_prompt_path"),
        ("rule_context", "rule_context"),
        ("output_dir", "output_dir"),
        ("max_rounds", "max_rounds"),
        ("badcase_pass_rate", "badcase_pass_rate"),
        ("badcases_threshold", "badcases_threshold"),
        ("workers", "workers"),
        ("max_cases", "max_cases"),
    ):
        _set_if_empty(args, attr, run.get(key))

    for attr in (
        "workers",
        "max_rounds",
        "badcase_pass_rate",
        "badcases_threshold",
        "max_cases",
    ):
        if getattr(args, attr, None) is None:
            setattr(args, attr, _RUN_DEFAULTS[attr])

    args.model = llm_model_key(cfg)  # type: ignore[attr-defined]
    args._config = cfg  # type: ignore[attr-defined]
