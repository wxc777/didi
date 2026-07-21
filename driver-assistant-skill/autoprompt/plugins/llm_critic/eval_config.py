"""评估插件 runner_eval.sh 独立配置加载。"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Optional

import yaml

MODULE_DIR = Path(__file__).resolve().parent
DEFAULT_EVAL_CONFIG_PATH = MODULE_DIR / "eval_config.yaml"

_DEFAULTS = {
    "workers": 4,
    "max_cases": 0,
    "eval_model": "deepseek",
    "generation_model": None,
    "group_id": "run",
}

DEFAULT_GROUP_ID = _DEFAULTS["group_id"]


def load_eval_config(path: Optional[Path | str] = None) -> dict[str, Any]:
    cfg_path = Path(path) if path else DEFAULT_EVAL_CONFIG_PATH
    out = dict(_DEFAULTS)
    if not cfg_path.is_file():
        return out
    data = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        for key, val in data.items():
            if val is not None:
                out[key] = val
    return out


def _shell_export(cfg: dict[str, Any]) -> None:
    for key, val in cfg.items():
        if val is None:
            continue
        text = str(val).replace("'", "'\\''")
        print(f"{key.upper()}='{text}'")


def main() -> None:
    parser = argparse.ArgumentParser(description="读取 eval_config.yaml")
    parser.add_argument("--config", type=str, default=None)
    parser.add_argument("--shell-export", action="store_true", help="输出 KEY='value' 供 bash eval")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    args = parser.parse_args()
    cfg = load_eval_config(args.config)
    if args.shell_export:
        _shell_export(cfg)
    elif args.json:
        print(json.dumps(cfg, ensure_ascii=False))
    else:
        for k, v in cfg.items():
            print(f"{k}: {v}")


if __name__ == "__main__":
    main()
