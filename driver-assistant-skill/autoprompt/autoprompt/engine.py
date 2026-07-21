# -*- coding: utf-8 -*-
"""
autoprompt: 基于 badcase 整体性归因的 system prompt 自动优化（通用版）。

流程：收集 badcase → 整合 → 优化 → [评估插件] → 迭代
评测结构由 --eval-schema 提供；评估执行通过 config.yaml 的 eval_runner 插件完成。
前置步骤：--extract-schema-only 从 eval jsonl 提取评测结构。
"""

from __future__ import annotations

import argparse
import json
import os
import shlex
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Literal, Optional

_REPO_ROOT = Path(__file__).resolve().parent.parent
_MODULE_DIR = Path(__file__).resolve().parent

from autoprompt.config import (
    FALLBACK_BADCASE_THRESHOLD,
    apply_config_to_args,
    default_config_path,
    load_config,
    llm_max_tokens,
    llm_model_key,
    llm_temperature,
    resolve_autoprompt_llm,
    llm_enable_thinking,
    resolve_data_source_path as config_resolve_data_source_path,
    resolve_repo_path,
    resolve_system_prompt_path as config_resolve_system_prompt_path,
)
from autoprompt.critic import compute_final_score_10, ensure_critic_shape, format_pass
from autoprompt.reports import summarize, write_md
from autoprompt.llm import LLMRequest

PrimaryMetricKind = Literal["pass_rate", "score_mean"]

_DEFAULT_DIM_LABELS = {
    "format": "格式", "tools": "工具逻辑", "content": "内容质量",
    "accuracy": "准确性", "safety": "安全性", "relevance": "相关性",
    "completeness": "完整性", "fluency": "流畅度", "logic": "逻辑",
}

PROMPT_PER_SAMPLE = _MODULE_DIR / "prompts" / "autoprompt_integrator_per_sample.txt"
PROMPT_GROUP_MERGE = _MODULE_DIR / "prompts" / "autoprompt_integrator_group.txt"
PROMPT_AGGREGATE = _MODULE_DIR / "prompts" / "autoprompt_integrator_aggregate.txt"
PROMPT_AGGREGATE_WITH_RULE = _MODULE_DIR / "prompts" / "autoprompt_integrator_aggregate_with_rule.txt"
PROMPT_OPTIMIZER = _MODULE_DIR / "prompts" / "autoprompt_optimizer.txt"
PROMPT_OPTIMIZER_WITH_RULE = _MODULE_DIR / "prompts" / "autoprompt_optimizer_with_rule.txt" 

MANIFEST_NAME = "run_manifest.json"


def _is_nonempty(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, tuple, set)):
        return len(value) > 0
    if isinstance(value, dict):
        return len(value) > 0
    return True


@dataclass(frozen=True)
class DimSpec:
    """可优化维度：critic 中的 score/reason 字段对。"""
    key: str
    score_key: str
    reason_key: str
    label: str


@dataclass
class EvalSchema:
    """从评估 jsonl 自动推断的评测结构、主指标与行字段映射。"""
    dimensions: tuple[DimSpec, ...]
    primary_metric: PrimaryMetricKind
    score_field: str
    pass_threshold: float
    primary_metric_label: str = ""
    response_field: str = "answer"
    input_field: str = "user_input"
    history_field: str = "history"
    critic_field: str = "critic"

    @property
    def dimension_keys(self) -> tuple[str, ...]:
        return tuple(d.key for d in self.dimensions)

    def label_for(self, key: str) -> str:
        for d in self.dimensions:
            if d.key == key:
                return d.label
        return key

    def dim_by_key(self, key: str) -> Optional[DimSpec]:
        for d in self.dimensions:
            if d.key == key:
                return d
        return None

    def to_dict(self) -> dict:
        return {
            "dimensions": [
                {"key": d.key, "score_key": d.score_key, "reason_key": d.reason_key, "label": d.label}
                for d in self.dimensions
            ],
            "primary_metric": self.primary_metric,
            "score_field": self.score_field,
            "pass_threshold": self.pass_threshold,
            "primary_metric_label": self.primary_metric_label,
            "row_layout": {
                "response_field": self.response_field,
                "input_field": self.input_field,
                "history_field": self.history_field,
                "critic_field": self.critic_field,
            },
        }


def _default_dim_label(key: str) -> str:
    if key in _DEFAULT_DIM_LABELS:
        return _DEFAULT_DIM_LABELS[key]
    return key.replace("_", " ").strip() or key


_AGGREGATE_SCORE_FIELDS = ("final_score_10", "final_score", "total_score", "overall_score")


def _normalize_primary_metric(raw: str) -> PrimaryMetricKind:
    pm = str(raw or "score_mean").strip()
    if pm == "composite":
        return "score_mean"
    if pm not in ("pass_rate", "score_mean"):
        raise ValueError(f"primary_metric 无效: {pm!r}，须为 pass_rate|score_mean")
    return pm  # type: ignore[return-value]


def _detect_aggregate_score_field(critic: dict) -> Optional[str]:
    for key in _AGGREGATE_SCORE_FIELDS:
        if key in critic:
            try:
                float(critic[key])
                return key
            except (TypeError, ValueError):
                continue
    return None


def _apply_primary_metric_hints(parsed: dict, sample_critic: dict) -> dict:
    """按样本显式字段确定单一主指标，不混合综合分与通过率。"""
    parsed = dict(parsed)
    bool_field = _detect_boolean_pass_field(sample_critic)
    agg_field = _detect_aggregate_score_field(sample_critic)
    if bool_field:
        parsed["primary_metric"] = "pass_rate"
        parsed["score_field"] = bool_field
        parsed.pop("pass_threshold", None)
        if not str(parsed.get("primary_metric_label") or "").strip():
            parsed["primary_metric_label"] = f"通过率({bool_field})"
        return parsed
    if agg_field:
        parsed["primary_metric"] = "score_mean"
        parsed["score_field"] = agg_field
        if not str(parsed.get("primary_metric_label") or "").strip():
            parsed["primary_metric_label"] = f"均值({agg_field})"
        return parsed
    if parsed.get("primary_metric") == "composite":
        parsed["primary_metric"] = "score_mean"
    return parsed

_DEFAULT_SCHEMA_EXTRACT = """你是评估结果结构分析专家。根据**整行 eval jsonl 样本**（顶层字段 + critic 子对象）及分数分布摘要，推断：
1. **row_layout**：各语义角色对应的**实际字段名**（必须来自样本顶层/critic 已有 key，不要臆造）
   - response_field：模型助理回复正文（如 answer / model_response）
   - input_field：用户/司机当前轮输入（如 user_input / driver_question）
   - history_field：多轮对话列表（如 history / messages；无则填空字符串）
   - critic_field：评测结果对象（通常为 critic）
2. **dimensions**：critic 内可优化维度（score 与 reason/comment/evidence 等成对或可归因的字段）
3. **primary_metric**（单一主指标，用于判断 prompt 优化是否接受；禁止把综合分与通过率再混合）

主指标选择（互斥，只选一个）：
- critic 内存在**显式聚合分数字段**（如 final_score_10 / final_score / total_score）→ primary_metric=score_mean，score_field=该字段；主指标=该字段全量均值
- critic 内存在**显式布尔通过字段**（passed / correct / is_correct / success）→ primary_metric=pass_rate，score_field=该字段；主指标=该字段为 true 的占比，**不要** pass_threshold
- 以上都没有 → primary_metric=pass_rate，score_field=最合适的数值分数字段；pass_threshold 由量纲推断（0-10→6，0-1→0.6）；主指标=分数>=阈值的样本占比

注意：通过率若由数值分+阈值得出，仅在没有显式聚合分或布尔通过字段时才作为主指标；badcase 筛选可仍用阈值，但不得与聚合分均值再平均。

只输出 JSON（无代码围栏）：
{"row_layout":{"response_field":"...","input_field":"...","history_field":"...","critic_field":"critic"},"dimensions":[{"key":"...","score_key":"...","reason_key":"...","label":"中文名"}],"primary_metric":"pass_rate|score_mean","score_field":"...","primary_metric_label":"简短中文说明","pass_threshold":6.0}"""


def _parse_schema_llm_json(text: str) -> Optional[dict]:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[-1]
        if cleaned.endswith("```"):
            cleaned = cleaned.rsplit("```", 1)[0]
    try:
        data = json.loads(cleaned)
        return data if isinstance(data, dict) else None
    except json.JSONDecodeError:
        start, end = cleaned.find("{"), cleaned.rfind("}")
        if start >= 0 and end > start:
            try:
                return json.loads(cleaned[start : end + 1])
            except json.JSONDecodeError:
                return None
    return None


def _row_layout_from_payload(payload: dict) -> dict[str, str]:
    layout = payload.get("row_layout")
    if not isinstance(layout, dict):
        layout = {}
    out: dict[str, str] = {}
    for key, default in (
        ("response_field", "answer"),
        ("input_field", "user_input"),
        ("history_field", "history"),
        ("critic_field", "critic"),
    ):
        raw = layout.get(key, payload.get(key, default))
        out[key] = str(raw or default).strip() or default
    return out


def _schema_from_payload(payload: dict, *, threshold: Optional[float] = None) -> EvalSchema:
    raw_dims = payload.get("dimensions")
    if not isinstance(raw_dims, list) or not raw_dims:
        raise ValueError("schema 配置缺少非空 dimensions 列表")
    dims: list[DimSpec] = []
    for item in raw_dims:
        if not isinstance(item, dict):
            continue
        key = str(item.get("key") or "").strip()
        sk = str(item.get("score_key") or "").strip()
        if not key or not sk:
            continue
        rk = str(item.get("reason_key") or "").strip()
        label = str(item.get("label") or "").strip() or _default_dim_label(key)
        dims.append(DimSpec(key=key, score_key=sk, reason_key=rk, label=label))
    if not dims:
        raise ValueError("schema 配置中 dimensions 无有效项")
    pm = _normalize_primary_metric(str(payload.get("primary_metric") or "score_mean"))
    sf = str(payload.get("score_field") or "final_score_10").strip() or "final_score_10"
    label = str(payload.get("primary_metric_label") or "").strip() or sf
    th = payload.get("pass_threshold")
    if th is not None:
        try:
            pass_threshold = float(th)
        except (TypeError, ValueError):
            pass_threshold = threshold if threshold is not None else FALLBACK_BADCASE_THRESHOLD
    elif threshold is not None:
        pass_threshold = float(threshold)
    else:
        pass_threshold = FALLBACK_BADCASE_THRESHOLD
    layout = _row_layout_from_payload(payload)
    return EvalSchema(
        dimensions=tuple(dims),
        primary_metric=pm,  # type: ignore[arg-type]
        score_field=sf,
        pass_threshold=pass_threshold,
        primary_metric_label=label,
        response_field=layout["response_field"],
        input_field=layout["input_field"],
        history_field=layout["history_field"],
        critic_field=layout["critic_field"],
    )


def load_eval_schema_from_config(path: Path, *, threshold: Optional[float] = None) -> EvalSchema:
    """从用户配置文件加载评测维度与主指标。"""
    if not path.is_file():
        raise FileNotFoundError(f"eval schema 配置文件不存在: {path}")
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"{path}: 根节点须为 JSON 对象")
    fallback = threshold if threshold is not None else FALLBACK_BADCASE_THRESHOLD
    schema = _schema_from_payload(payload, threshold=fallback)
    print(
        f"[schema] 已加载配置 {path.name}：{len(schema.dimensions)} 个维度 "
        f"({', '.join(d.label for d in schema.dimensions)})；"
        f"主指标={schema.primary_metric_label}；pass_threshold={schema.pass_threshold}"
    )
    return schema


def _first_sample_row(rows: list[dict]) -> dict:
    for row in rows:
        if isinstance(row, dict) and row:
            return row
    raise ValueError("评估 jsonl 为空，无法进行 LLM schema 识别")


def _first_sample_critic(rows: list[dict], *, critic_field: str = "critic") -> dict:
    for row in rows:
        critic = row.get(critic_field)
        if isinstance(critic, dict) and critic:
            return critic
    raise ValueError("评估 jsonl 中无有效 critic 样本，无法进行 LLM schema 识别")


def _truncate_for_llm(obj: Any, *, max_str: int = 800) -> Any:
    if isinstance(obj, str):
        return obj if len(obj) <= max_str else obj[:max_str] + "…"
    if isinstance(obj, list):
        return [_truncate_for_llm(x, max_str=max_str) for x in obj[:12]]
    if isinstance(obj, dict):
        return {k: _truncate_for_llm(v, max_str=max_str) for k, v in obj.items()}
    return obj


def infer_row_layout_heuristic(row: dict) -> dict[str, str]:
    """LLM 未返回 row_layout 时，从样本结构启发式推断字段名（不依赖固定业务字段表）。"""
    if not isinstance(row, dict):
        return _row_layout_from_payload({})

    if isinstance(row.get("critic"), dict) and row["critic"]:
        critic_field = "critic"
    else:
        critic_field = "critic"
        for key, val in row.items():
            if not isinstance(val, dict) or not val:
                continue
            low = key.lower()
            if low in {"critic", "evaluation", "eval", "feedback", "judge"}:
                critic_field = key
                break
        else:
            for key, val in row.items():
                if isinstance(val, dict) and val and any(
                    isinstance(v, (int, float, bool))
                    or (isinstance(v, str) and "score" in sub_key.lower())
                    for sub_key, v in val.items()
                ):
                    critic_field = key
                    break

    skip_keys = {
        critic_field, "messages", "history", "trace_id", "trace_url", "group_id",
        "timestamp", "critic_model", "answer_model", "finish_reason", "scenario",
        "sample_type", "his_len", "expected_behavior",
    }
    best_key, best_len = "answer", 0
    for key, val in row.items():
        if key in skip_keys or isinstance(val, (dict, list, bool, int, float)):
            continue
        if isinstance(val, str):
            n = len(val.strip())
            if n > best_len:
                best_len = n
                best_key = key

    input_field = ""
    for key in row:
        low = key.lower()
        if any(token in low for token in ("question", "input", "query", "prompt", "utterance")):
            val = row.get(key)
            if isinstance(val, str) and val.strip():
                input_field = key
                break

    history_field = ""
    for key in ("history", "messages", "chat_history", "conversation"):
        if isinstance(row.get(key), list):
            history_field = key
            break

    return {
        "response_field": best_key,
        "input_field": input_field or "user_input",
        "history_field": history_field,
        "critic_field": critic_field,
    }


def row_critic(row: dict, schema: EvalSchema) -> dict:
    critic = row.get(schema.critic_field)
    return critic if isinstance(critic, dict) else {}


def row_response(row: dict, schema: EvalSchema) -> str:
    for key in (schema.response_field, "answer"):
        if not key:
            continue
        val = row.get(key)
        if val is not None and str(val).strip():
            return str(val).strip()
    return ""


def row_input_text(row: dict, schema: EvalSchema) -> str:
    for key in (schema.input_field, "user_input", "driver_question"):
        if not key:
            continue
        val = row.get(key)
        if val is not None and str(val).strip():
            return str(val).strip()
    return "无"


def row_has_response(row: dict, schema: EvalSchema) -> bool:
    return bool(row_response(row, schema))


def _detect_boolean_pass_field(critic: dict) -> Optional[str]:
    for key, val in critic.items():
        if isinstance(val, bool) and any(
            token in key.lower() for token in ("pass", "correct", "success", "valid")
        ):
            return key
    for key, val in critic.items():
        if isinstance(val, bool):
            return key
    return None


def _apply_boolean_pass_hint(parsed: dict, sample_critic: dict) -> dict:
    return _apply_primary_metric_hints(parsed, sample_critic)


def _score_distribution_hint(rows: list[dict], schema: Optional[EvalSchema] = None) -> str:
    """从 eval jsonl 汇总主分数分布，供 LLM / 规则推断量纲。"""
    values: list[float] = []
    for row in rows:
        critic = row_critic(row, schema) if schema else {}
        if not critic and isinstance(row.get("critic"), dict):
            critic = row["critic"]
        if not critic:
            continue
        if schema and schema.score_field not in ("passed", "__dim_mean__"):
            raw = critic.get(schema.score_field)
            if raw is not None and not isinstance(raw, bool):
                try:
                    values.append(float(raw))
                    continue
                except (TypeError, ValueError):
                    pass
        for _key, raw in critic.items():
            if isinstance(raw, bool):
                continue
            try:
                values.append(float(raw))
            except (TypeError, ValueError):
                continue
    if not values:
        return "（无可用数值分数字段，可能为布尔 pass/correct 型主指标）"
    values.sort()
    n = len(values)
    median = values[n // 2] if n % 2 else (values[n // 2 - 1] + values[n // 2]) / 2
    return (
        f"样本数={n}，min={values[0]:.4f}，max={values[-1]:.4f}，"
        f"median={median:.4f}，mean={sum(values) / n:.4f}"
    )


def _is_boolean_pass_schema(schema: EvalSchema, sample_critic: Optional[dict] = None) -> bool:
    """显式布尔通过字段：直接读 true/false，不与阈值比较。"""
    if schema.primary_metric != "pass_rate":
        return False
    if sample_critic is not None:
        return isinstance(sample_critic.get(schema.score_field), bool)
    return False


def infer_pass_threshold(
    rows: list[dict],
    schema: EvalSchema,
) -> tuple[float, str]:
    """LLM 模式 fallback：布尔主指标无需数值阈值；数值型按分数量纲推断。"""
    if _is_boolean_pass_schema(schema):
        return 0.5, f"布尔主指标 {schema.score_field!r}，badcase=未通过（无需数值阈值）"

    values: list[float] = []
    for row in rows:
        if not row_has_response(row, schema):
            continue
        critic = row_critic(row, schema)
        if is_invalid_eval_sample(critic, schema):
            continue
        values.append(_final_score(row, schema))

    if not values:
        return FALLBACK_BADCASE_THRESHOLD, "无有效数值分数，回退默认 6.0"

    max_val = max(values)
    if max_val <= 1.5:
        return 0.6, f"分数上界 {max_val:.3f}，判定 0-1 量纲 → threshold=0.6"
    return 6.0, f"分数上界 {max_val:.3f}，判定 0-10 量纲 → threshold=6.0"


def extract_eval_schema_llm(
    rows: list[dict],
    *,
    threshold: Optional[float],
    llm: Any,
) -> EvalSchema:
    """通过 LLM 从评估样本自动识别 row_layout、维度、主指标与 pass_threshold。"""
    if llm is None:
        raise ValueError("LLM 未配置，无法自动识别 eval schema")
    sample_row = _first_sample_row(rows)
    sample_critic = _first_sample_critic(rows, critic_field=infer_row_layout_heuristic(sample_row)["critic_field"])
    user = (
        f"## 样本顶层字段\n{json.dumps(sorted(sample_row.keys()), ensure_ascii=False)}\n\n"
        f"## 样本（内容已截断）\n{json.dumps(_truncate_for_llm(sample_row), ensure_ascii=False, indent=2)}\n\n"
        f"## critic 字段列表\n{json.dumps(sorted(sample_critic.keys()), ensure_ascii=False)}\n\n"
        f"## 分数分布摘要\n{_score_distribution_hint(rows)}"
    )
    raw = llm.call(system=_DEFAULT_SCHEMA_EXTRACT, user=user, max_tokens=4096)
    parsed = _parse_schema_llm_json(raw)
    if not parsed:
        raise RuntimeError(f"LLM schema 识别返回无法解析的 JSON: {raw[:500]}")
    if not isinstance(parsed.get("row_layout"), dict):
        parsed = dict(parsed)
        parsed["row_layout"] = infer_row_layout_heuristic(sample_row)
    parsed = _apply_boolean_pass_hint(parsed, sample_critic)

    has_llm_threshold = (
        parsed.get("pass_threshold") is not None
        and parsed.get("primary_metric") != "pass_rate"
    )
    if has_llm_threshold:
        schema = _schema_from_payload(parsed, threshold=threshold)
        threshold_src = "LLM"
    elif threshold is not None:
        schema = _schema_from_payload(parsed, threshold=threshold)
        threshold_src = "CLI"
    else:
        schema = _schema_from_payload(parsed, threshold=None)
        inferred, reason = infer_pass_threshold(rows, schema)
        schema.pass_threshold = inferred
        threshold_src = reason

    print(
        f"[schema] LLM 识别 {len(schema.dimensions)} 个维度 "
        f"({', '.join(d.label for d in schema.dimensions)})；"
        f"主指标={schema.primary_metric_label}；pass_threshold={schema.pass_threshold}（{threshold_src}）；"
        f"row_layout={schema.response_field}/{schema.input_field}/{schema.critic_field}"
    )
    return schema


def save_eval_schema(schema: EvalSchema, path: Path) -> Path:
    """将评测结构写入 JSON 配置文件。"""
    path = path.resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(schema.to_dict(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return path


def resolve_schema_llm(cfg: dict) -> LLMRequest:
    """schema 提取专用 LLM（与整合/优化共用 config.yaml llm 配置）。"""
    return resolve_autoprompt_llm(cfg)


def default_autoprompt_out_root() -> Path:
    """默认输出：output/autoprompt/YYYYMMDD/HHMMSS/"""
    now = datetime.now()
    return _REPO_ROOT / "output" / "autoprompt" / now.strftime("%Y%m%d") / now.strftime("%H%M%S")

_DEFAULT_PER_SAMPLE = """你是 system prompt 细粒度诊断专家（单样本阶段）。
原则：最小改动、细粒度局部优化——只分析本样本在【{dimension_label}】维度的失败原因，给出**局部**修改建议，禁止全量重写。

输入包含：原 system prompt、司机输入/偏好、助理回复、该维度 Critic 反馈。
输出要求（纯文本，不要代码围栏）：
1. trace_id
2. 失败根因（1-3 句，紧扣 {dimension_label}）
3. 建议修改的 prompt 局部章节/条款（引用原文标题或关键词）
4. 具体修改建议（收紧/澄清/删除/增补，尽量 1-2 条可执行规则，避免大量的增补约束防止提示词越来越臃肿）
5. 一些情况可能是由于系统提示词过长导致指令不遵循，可以考虑删除/合并一些重复部分（不要大段删除）进行细粒度的压缩优化
禁止：删除无关章节、跨维度发散、与业务规则冲突的建议。"""

_DEFAULT_GROUP_MERGE = """你是 badcase 共性归因专家（分组整合阶段）。
原则：最大归因整合——将同维度下多条单样本修改建议**去重、归纳、合并**为共性调优方向，避免逐条堆砌。

当前整合维度：【{dimension_label}】
任务：阅读下方所有样本的修改建议，输出该维度的**整合修改建议**（纯文本）：
1. 共性错误模式（2-5 条）
2. 建议统一调整的 prompt 局部章节（列出章节名/关键词）
3. 整合后的修改建议（3-8 条可执行规则，去重合并，禁止重复啰嗦）
4. 需保留不变的原有规则（简要说明，体现最小改动）

若样本建议互相矛盾，以多数共性为准，并注明例外处理。"""

_DEFAULT_AGGREGATE_WITH_RULE = """你是 system prompt 总体修改方案专家（聚合阶段）。
原则：在{dimensions_desc}整合建议基础上，结合业务规则（Rule Context），产出**总体修改建议**。

硬性约束：
1. 修改建议不得违反 Rule Context 中的业务逻辑与硬约束
2. 遵循最小改动：仅列出必须改的局部，保留其余有效规则
3. 细粒度：指明每个改动点对应的 prompt 章节/位置
4. 禁止输出完整 system prompt，只输出修改方案

输出结构（纯文本）：
## 总体诊断摘要
## 按章节的局部修改清单（章节 → 原意保留 / 修改动作 / 新规则草案）
## 跨维度冲突处理（如有）
## 明确禁止的改动（防止过度优化）"""

_DEFAULT_AGGREGATE_NO_RULE = """你是 system prompt 总体修改方案专家（聚合阶段）。
原则：在{dimensions_desc}整合建议基础上，产出**总体修改建议**。

硬性约束：
1. 遵循最小改动：仅列出必须改的局部，保留其余有效规则
2. 细粒度：指明每个改动点对应的 prompt 章节/位置
3. 禁止输出完整 system prompt，只输出修改方案

输出结构（纯文本）：
## 总体诊断摘要
## 按章节的局部修改清单（章节 → 原意保留 / 修改动作 / 新规则草案）
## 跨维度冲突处理（如有）
## 明确禁止的改动（防止过度优化）"""

_DEFAULT_OPTIMIZER_WITH_RULE = """你是 system prompt 局部修订执行专家。
原则：严格按「总体修改建议」做**最小改动、细粒度局部**修订，直接输出完整的新 system prompt，不要解释。

硬性要求：
1. 只输出修订后的完整 system prompt 正文，无解释、无代码围栏
2. 未在修改建议中提及的章节，原文逐字保留
3. 仅对建议点名的局部做收紧/澄清/删除/增补，禁止无关大段重写
4. 不得违反修改建议中标注的业务规则边界
5. 保留原文中的关键格式协议结构（如 XML 标签、JSON 块等）"""

_DEFAULT_OPTIMIZER_NO_RULE = """你是 system prompt 局部修订执行专家。
原则：严格按「总体修改建议」做**最小改动、细粒度局部**修订，直接输出完整的新 system prompt，不要解释。

硬性要求：
1. 只输出修订后的完整 system prompt 正文，无解释、无代码围栏
2. 未在修改建议中提及的章节，原文逐字保留
3. 仅对建议点名的局部做收紧/澄清/删除/增补，禁止无关大段重写
4. 保留原文中的关键格式协议结构（如 XML 标签、JSON 块等）"""


def _dimensions_desc(schema: EvalSchema) -> str:
    labels = [d.label for d in schema.dimensions]
    if not labels:
        return "各评测维度"
    if len(labels) == 1:
        return f"【{labels[0]}】"
    return "、".join(f"【{x}】" for x in labels) + " 等方面"


def _aggregate_default_prompt(*, has_rule_context: bool, schema: EvalSchema) -> str:
    tpl = _DEFAULT_AGGREGATE_WITH_RULE if has_rule_context else _DEFAULT_AGGREGATE_NO_RULE
    return tpl.format(dimensions_desc=_dimensions_desc(schema))


def _optimizer_default_prompt(*, has_rule_context: bool) -> str:
    return _DEFAULT_OPTIMIZER_WITH_RULE if has_rule_context else _DEFAULT_OPTIMIZER_NO_RULE


def _aggregate_prompt_path(*, has_rule_context: bool) -> Path:
    return PROMPT_AGGREGATE_WITH_RULE if has_rule_context else PROMPT_AGGREGATE


def _optimizer_prompt_path(*, has_rule_context: bool) -> Path:
    return PROMPT_OPTIMIZER_WITH_RULE if has_rule_context else PROMPT_OPTIMIZER


@dataclass
class BenchmarkStats:
    total_cases: int
    mean_final_score_10: float
    format_pass_rate: float
    mean_score_format_raw: float
    score_pass_rate: float = 0.0
    primary_value: float = 0.0
    primary_metric: str = "score_mean"
    primary_metric_label: str = ""

    def to_dict(self) -> dict:
        return {
            "total_cases": self.total_cases,
            "mean_final_score_10": self.mean_final_score_10,
            "format_pass_rate": self.format_pass_rate,
            "mean_score_format_raw": self.mean_score_format_raw,
            "score_pass_rate": self.score_pass_rate,
            "primary_value": self.primary_value,
            "primary_metric": self.primary_metric,
            "primary_metric_label": self.primary_metric_label,
        }


@dataclass
class RoundResult:
    round_num: int
    work_dir: Path
    previous_score: float
    previous_pass_rate: float = 0.0
    previous_primary_value: float = 0.0
    candidate_score: Optional[float] = None
    candidate_pass_rate: Optional[float] = None
    candidate_primary_value: Optional[float] = None
    new_prompt: str = ""
    badcase_gate_passed: bool = False
    accepted: bool = False
    no_badcases: bool = False
    decision: dict = field(default_factory=dict)
    final_eval_path: Optional[Path] = None


@dataclass
class PromptCheckpoint:
    """某一时刻的 prompt 及其全量评估快照，用于 badcase 收集与回滚。"""

    prompt: str
    eval_rows: list[dict]
    pass_rate: float
    mean_score: float
    primary_value: float
    primary_metric: str
    source: str


@dataclass
class AnnotatedBadcase:
    row: dict
    worst_dimension: str
    dimension_scores: dict[str, int] = field(default_factory=dict)


def _safe_int(v: Any, *, default: int = 0) -> int:
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


def _load_prompt_template(path: Path, default: str, **fmt: str) -> str:
    body = path.read_text(encoding="utf-8").strip() if path.is_file() else ""
    if not body:
        print(f"[WARN] {path.name} 为空，使用内置默认提示词")
        body = default
    if fmt:
        body = body.format(**fmt)
    return body


def load_eval_jsonl(path: Path) -> list[dict]:
    rows: list[dict] = []
    with open(path, "r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            if not isinstance(row, dict):
                raise ValueError(f"{path}:{line_no}: each line must be a JSON object")
            rows.append(row)
    return rows


def _final_score(row: dict, schema: Optional[EvalSchema] = None) -> float:
    if schema is None:
        critic = row.get("critic")
    else:
        critic = row_critic(row, schema)
    if not isinstance(critic, dict):
        return 0.0
    if schema is None:
        stored = critic.get("final_score_10")
        if stored is not None:
            try:
                return float(stored)
            except (TypeError, ValueError):
                pass
        return compute_final_score_10(critic)

    if schema.score_field == "__dim_mean__":
        scores = dimension_scores(critic, schema)
        if not scores:
            return 0.0
        return round(sum(scores.values()) / len(scores), 2)

    if schema.score_field == "passed":
        return 10.0 if bool(critic.get("passed")) else 0.0

    stored = critic.get(schema.score_field)
    if stored is not None:
        try:
            return float(stored)
        except (TypeError, ValueError):
            pass

    if schema.score_field == "final_score_10" or "final_score_10" in critic:
        fs = critic.get("final_score_10")
        if fs is not None:
            try:
                return float(fs)
            except (TypeError, ValueError):
                pass
        return compute_final_score_10(critic)

    scores = dimension_scores(critic, schema)
    if scores:
        return round(sum(scores.values()) / len(scores), 2)
    return 0.0


def _dim_score_normalized(critic: dict, dim: DimSpec) -> int:
    raw = critic.get(dim.score_key)
    if dim.score_key == "score_format":
        sf = _safe_int(raw, default=0)
        return 10 if sf in (1, 2) else 0
    return max(0, min(10, _safe_int(raw, default=0)))


def dimension_scores(critic: dict, schema: EvalSchema) -> dict[str, int]:
    return {d.key: _dim_score_normalized(critic, d) for d in schema.dimensions}


def is_all_zero_dimension_scores(critic: dict, schema: EvalSchema) -> bool:
    if not schema.dimensions:
        return False
    scores = dimension_scores(critic, schema)
    return all(scores.get(dim.key, 0) == 0 for dim in schema.dimensions)


def _critic_field_value(critic: dict, field_key: str) -> Any:
    if not field_key:
        return None
    if "." not in field_key:
        return critic.get(field_key)
    cur: Any = critic
    for part in field_key.split("."):
        if not isinstance(cur, dict):
            return None
        cur = cur.get(part)
    return cur


def _dimension_reason_nonempty(critic: dict, dim: DimSpec) -> bool:
    if not dim.reason_key:
        return False
    return bool(str(_critic_field_value(critic, dim.reason_key) or "").strip())


def is_invalid_eval_sample(critic: dict, schema: EvalSchema) -> bool:
    """各维度得分均为 0 且对应 reason 均为空时视为无效，不参与 badcase 归因。"""
    if not schema.dimensions:
        return False
    if not is_all_zero_dimension_scores(critic, schema):
        return False
    return all(not _dimension_reason_nonempty(critic, dim) for dim in schema.dimensions)


def is_badcase(row: dict, *, schema: EvalSchema) -> bool:
    if not row_has_response(row, schema):
        return False
    critic = row_critic(row, schema)
    if not critic:
        return False
    if is_invalid_eval_sample(critic, schema):
        return False
    if _is_boolean_pass_schema(schema, critic):
        return not bool(critic.get(schema.score_field))
    return _final_score(row, schema) < schema.pass_threshold


def filter_badcases(rows: list[dict], *, schema: EvalSchema) -> list[dict]:
    return [r for r in rows if is_badcase(r, schema=schema)]


def count_invalid_eval_samples(rows: list[dict], *, schema: EvalSchema) -> int:
    n = 0
    for row in rows:
        if not row_has_response(row, schema):
            continue
        critic = row_critic(row, schema)
        if critic and is_invalid_eval_sample(critic, schema):
            n += 1
    return n


def pick_worst_dimension(critic: dict, schema: EvalSchema) -> str:
    scores = dimension_scores(critic, schema)
    if not scores or all(v == 0 for v in scores.values()):
        return schema.dimensions[0].key if schema.dimensions else "content"
    min_val = min(scores.values())
    for dim in schema.dimensions:
        if scores.get(dim.key, 0) == min_val:
            return dim.key
    return schema.dimensions[-1].key


def annotate_badcases(rows: list[dict], *, schema: EvalSchema) -> list[AnnotatedBadcase]:
    out: list[AnnotatedBadcase] = []
    for row in rows:
        critic = row_critic(row, schema)
        if not critic:
            critic = ensure_critic_shape(None)
        if is_invalid_eval_sample(critic, schema):
            continue
        scores = dimension_scores(critic, schema)
        out.append(
            AnnotatedBadcase(
                row=row,
                worst_dimension=pick_worst_dimension(critic, schema),
                dimension_scores=scores,
            )
        )
    return out


def group_by_dimension(
    annotated: list[AnnotatedBadcase],
    schema: EvalSchema,
) -> dict[str, list[AnnotatedBadcase]]:
    groups: dict[str, list[AnnotatedBadcase]] = {d.key: [] for d in schema.dimensions}
    for item in annotated:
        key = item.worst_dimension
        if key not in groups:
            groups[key] = []
        groups[key].append(item)
    return groups


def _row_passed(row: dict, schema: EvalSchema) -> bool:
    critic = row_critic(row, schema)
    if not critic:
        return False
    if _is_boolean_pass_schema(schema, critic):
        return bool(critic.get(schema.score_field))
    return _final_score(row, schema) >= schema.pass_threshold


def _compute_primary_value(rows: list[dict], schema: EvalSchema) -> float:
    if not rows:
        return 0.0
    if schema.primary_metric == "pass_rate":
        passed = sum(1 for r in rows if _row_passed(r, schema))
        return round(passed / len(rows), 4)
    finals = [_final_score(r, schema) for r in rows]
    return round(sum(finals) / len(finals), 3)


def compute_stats(
    rows: list[dict],
    *,
    schema: EvalSchema,
    score_threshold: Optional[float] = None,
) -> BenchmarkStats:
    threshold = score_threshold if score_threshold is not None else schema.pass_threshold
    if not rows:
        return BenchmarkStats(
            0, 0.0, 0.0, 0.0, 0.0, 0.0,
            schema.primary_metric, schema.primary_metric_label,
        )
    finals: list[float] = []
    fmt_ok = 0
    fmt_raw_vals: list[int] = []
    score_pass = 0
    for row in rows:
        critic = row_critic(row, schema)
        if not critic:
            critic = ensure_critic_shape(None)
        final = _final_score(row, schema) if critic else 0.0
        finals.append(final)
        if format_pass(critic):
            fmt_ok += 1
        fmt_raw_vals.append(_safe_int(critic.get("score_format"), default=0))
        if _row_passed(row, schema):
            score_pass += 1
    n = len(rows)
    score_pass_rate = round(score_pass / n, 4)
    primary_value = _compute_primary_value(rows, schema)
    return BenchmarkStats(
        total_cases=n,
        mean_final_score_10=round(sum(finals) / n, 3),
        format_pass_rate=round(fmt_ok / n, 4),
        mean_score_format_raw=round(sum(fmt_raw_vals) / n, 4),
        score_pass_rate=score_pass_rate,
        primary_value=primary_value,
        primary_metric=schema.primary_metric,
        primary_metric_label=schema.primary_metric_label,
    )


def write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def save_manifest(out_root: Path, data: dict) -> None:
    write_json(out_root / MANIFEST_NAME, data)


def load_manifest(out_root: Path) -> dict:
    path = out_root / MANIFEST_NAME
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def empty_group_merged_text() -> str:
    return "（该维度无 badcase，无需修改）"


def _driver_preference_text(row: dict) -> str:
    dp = row.get("driver_preference")
    if dp is None:
        return "无"
    if isinstance(dp, str):
        return dp.strip() or "无"
    return json.dumps(dp, ensure_ascii=False, indent=2)


def _driver_input_text(row: dict, schema: EvalSchema) -> str:
    return row_input_text(row, schema)


def _dimension_score_key(dim: DimSpec) -> str:
    return dim.score_key


def _dimension_reason_key(dim: DimSpec) -> str:
    return dim.reason_key


def _dimension_reason(critic: dict, dim: DimSpec) -> str:
    if not dim.reason_key:
        return ""
    return str(_critic_field_value(critic, dim.reason_key) or "")


def _dimension_raw_score(critic: dict, dim: DimSpec) -> Any:
    return critic.get(dim.score_key)


def _history_messages_from_row(row: dict, schema: EvalSchema) -> list:
    hist = row.get(schema.history_field)
    if isinstance(hist, list) and hist:
        return hist
    msgs = row.get("messages")
    if isinstance(msgs, list) and msgs:
        return msgs
    return []


def _history_text(row: dict, schema: EvalSchema) -> str:
    msgs = _history_messages_from_row(row, schema)
    if not msgs:
        return "无"
    parts: list[str] = []
    for msg in msgs:
        if not isinstance(msg, dict):
            continue
        role = msg.get("role", "")
        label = "用户" if role == "user" else "助理" if role == "assistant" else str(role)
        parts.append(f"{label}：{msg.get('content', '')}")
    return "\n".join(parts) if parts else "无"


def _format_per_sample_context(row: dict, *, target_dim: DimSpec, schema: EvalSchema) -> str:
    """2a 单样本整合输入：仅包含目标维度的得分与 reason。"""
    critic = row_critic(row, schema)
    return (
        f"trace_id: {row.get('trace_id', '')}\n"
        f"历史对话:\n{_history_text(row, schema)}\n"
        f"司机问题: {_driver_input_text(row, schema)}\n"
        f"司机偏好: {_driver_preference_text(row)}\n"
        f"助理回复:\n{row_response(row, schema)}\n\n"
        f"【{target_dim.label}】维度\n"
        f"score: {_dimension_raw_score(critic, target_dim)}\n"
        f"reason: {_dimension_reason(critic, target_dim)}"
    )


class LLMCaller:
    def __init__(
        self,
        llm: LLMRequest,
        *,
        temperature: float = 0.3,
        max_tokens: int = 133840,
        enable_thinking: bool = False,
    ):
        self.llm = llm
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.enable_thinking = enable_thinking

    def call(self, *, system: str, user: str, max_tokens: Optional[int] = None) -> str:
        tok = max_tokens if max_tokens is not None else self.max_tokens
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]
        extra_body = {"chat_template_kwargs": {"thinking": True}} if self.enable_thinking else None
        answer, thinking, _ = self.llm.get_llm_resp(
            messages=messages,
            temperature=self.temperature,
            max_tokens=tok,
            stream=False,
            extra_body=extra_body,
        )
        text = (answer or thinking or "").strip()
        if not text:
            raise RuntimeError("LLM returned empty response")
        return text


# ── Step 1: 评估器（从输入 jsonl 收集 badcase 并分组）────────────────────

class BadcaseCollector:
    """从已有评测结果中筛选 badcase，并按最低分维度分组。"""

    @staticmethod
    def collect(
        rows: list[dict],
        *,
        schema: EvalSchema,
    ) -> tuple[list[AnnotatedBadcase], dict[str, list[AnnotatedBadcase]]]:
        skipped_invalid = count_invalid_eval_samples(rows, schema=schema)
        if skipped_invalid:
            print(
                f"[SKIP] {skipped_invalid} 条样本各维度得分均为 0 且 reason 均为空，"
                f"视为无效样本，跳过 badcase 归因"
            )
        bad_rows = filter_badcases(rows, schema=schema)
        annotated = annotate_badcases(bad_rows, schema=schema)
        groups = group_by_dimension(annotated, schema)
        return annotated, groups


# ── Step 2-3: 整合器 ─────────────────────────────────────────────────────

class Integrator:
    def __init__(self, llm: LLMCaller, *, schema: EvalSchema, has_rule_context: bool):
        self.llm = llm
        self.schema = schema
        self.has_rule_context = has_rule_context

    def per_sample_suggestion(
        self,
        *,
        system_prompt: str,
        case: dict,
        dimension: DimSpec,
    ) -> str:
        system = _load_prompt_template(
            PROMPT_PER_SAMPLE,
            _DEFAULT_PER_SAMPLE,
            dimension_label=dimension.label,
        )
        user = (
            f"## 目标优化维度\n{dimension.label} ({dimension.key})\n\n"
            f"## 原始 System Prompt\n{system_prompt}\n\n"
            f"## 失败样本\n{_format_per_sample_context(case, target_dim=dimension, schema=self.schema)}"
        )
        return self.llm.call(system=system, user=user)

    def merge_group_suggestions(
        self,
        *,
        dimension: DimSpec,
        per_sample_suggestions: list[dict],
    ) -> str:
        system = _load_prompt_template(
            PROMPT_GROUP_MERGE,
            _DEFAULT_GROUP_MERGE,
            dimension_label=dimension.label,
        )
        blocks = []
        for i, item in enumerate(per_sample_suggestions, start=1):
            blocks.append(
                f"### 样本 {i} | trace_id={item.get('trace_id', '')}\n"
                f"{item.get('suggestion', '')}"
            )
        user = (
            f"## 维度\n{dimension.label}\n\n"
            f"## 样本数\n{len(per_sample_suggestions)}\n\n"
            f"## 各样本修改建议\n\n" + "\n\n---\n\n".join(blocks)
        )
        return self.llm.call(system=system, user=user)

    def aggregate(
        self,
        *,
        system_prompt: str,
        rule_context: str,
        group_suggestions: dict[str, str],
    ) -> str:
        default_prompt = _aggregate_default_prompt(
            has_rule_context=self.has_rule_context,
            schema=self.schema,
        )
        system = _load_prompt_template(
            _aggregate_prompt_path(has_rule_context=self.has_rule_context),
            default_prompt,
            dimensions_desc=_dimensions_desc(self.schema),
        )
        parts = []
        for dim in self.schema.dimensions:
            text = group_suggestions.get(dim.key, "（该维度无 badcase）")
            parts.append(f"### {dim.label} 整合建议\n{text}")
        user_parts = [
            f"## 原始 System Prompt\n{system_prompt}\n",
        ]
        if self.has_rule_context and rule_context.strip():
            user_parts.append(
                f"## Rule Context（业务规则，修改建议不得违反）\n{rule_context}\n"
            )
        user_parts.append("## 各维度整合修改建议\n\n" + "\n\n".join(parts))
        return self.llm.call(system=system, user="\n\n".join(user_parts))


def run_per_sample_parallel(
    integrator: Integrator,
    *,
    system_prompt: str,
    items: list[AnnotatedBadcase],
    dimension: DimSpec,
    workers: int,
) -> list[dict]:
    if not items:
        return []

    def one(item: AnnotatedBadcase) -> dict:
        suggestion = integrator.per_sample_suggestion(
            system_prompt=system_prompt,
            case=item.row,
            dimension=dimension,
        )
        return {
            "trace_id": item.row.get("trace_id", ""),
            "worst_dimension": item.worst_dimension,
            "dimension_scores": item.dimension_scores,
            "suggestion": suggestion,
        }

    if workers <= 1:
        return [one(item) for item in items]

    results: list[Optional[dict]] = [None] * len(items)
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(one, item): i for i, item in enumerate(items)}
        for fut in as_completed(futs):
            results[futs[fut]] = fut.result()
    return [r for r in results if r is not None]


# ── Step 4: 优化器 ───────────────────────────────────────────────────────

class PromptOptimizer:
    def __init__(self, llm: LLMCaller, *, has_rule_context: bool):
        self.llm = llm
        self.has_rule_context = has_rule_context

    def apply(self, *, system_prompt: str, modification_plan: str) -> str:
        default_prompt = _optimizer_default_prompt(has_rule_context=self.has_rule_context)
        system = _load_prompt_template(
            _optimizer_prompt_path(has_rule_context=self.has_rule_context),
            default_prompt,
        )
        user = (
            f"## 原始 System Prompt\n{system_prompt}\n\n"
            f"## 总体修改建议\n{modification_plan}\n\n"
            "请直接输出修订后的完整 system prompt。"
        )
        return self.llm.call(system=system, user=user)


def _resolve_previous_eval_rows(
    *,
    previous_label: str,
    eval_path: Path,
    collect_eval_rows: Optional[list[dict]],
    max_cases: int,
) -> tuple[list[dict], str]:
    """返回对比基准的 eval rows 及其 label（即 system_prompt_input 的来源）。"""
    baseline_rows = load_eval_jsonl(eval_path)
    if max_cases > 0:
        baseline_rows = baseline_rows[:max_cases]
    if previous_label != "baseline" and collect_eval_rows is not None:
        rows = collect_eval_rows
        if max_cases > 0:
            rows = rows[:max_cases]
        return rows, previous_label
    return baseline_rows, "baseline"



def _format_metric_display(metric: str, value: float) -> str:
    if metric == "pass_rate":
        return f"{value * 100:.1f}%"
    return f"{value:.3f}"


def _format_metric_delta(metric: str, value: float) -> str:
    if metric == "pass_rate":
        return f"{value:+.1%}"
    return f"{value:+.3f}"


def _is_legacy_order_eval_schema(schema: EvalSchema) -> bool:
    return bool(set(schema.dimension_keys) & {"score_format", "score_tools", "score_content"})


def _dim_passed_binary(critic: dict, dim: DimSpec) -> Optional[bool]:
    raw = critic.get(dim.score_key)
    if raw is None:
        return None
    try:
        return float(raw) >= 1.0
    except (TypeError, ValueError):
        return _dim_score_normalized(critic, dim) > 0


def _dimension_pass_rate(cases: list[dict], dim: DimSpec, schema: EvalSchema) -> tuple[float, int]:
    n = len(cases)
    if not n:
        return 0.0, 0
    applicable = 0
    passed = 0
    for row in cases:
        cr = row_critic(row, schema)
        verdict = _dim_passed_binary(cr, dim)
        if verdict is None:
            continue
        applicable += 1
        if verdict:
            passed += 1
    if not applicable:
        return 0.0, 0
    denom = applicable if applicable < n else n
    return round(passed / denom, 4), applicable


def _summarize_schema_eval(label: str, cases: list[dict], schema: EvalSchema) -> dict:
    metric = schema.primary_metric
    if not cases:
        out: dict = {
            "label": label,
            "total_cases": 0,
            **_metric_meta(schema),
            metric: 0.0,
        }
        for dim in schema.dimensions:
            out[f"{dim.key}_pass_rate"] = 0.0
        return out

    out = {
        "label": label,
        "total_cases": len(cases),
        **_metric_meta(schema),
        metric: _compute_primary_value(cases, schema),
    }
    for dim in schema.dimensions:
        rate, applicable = _dimension_pass_rate(cases, dim, schema)
        out[f"{dim.key}_pass_rate"] = rate
        if applicable and applicable < len(cases):
            out[f"{dim.key}_applicable_cases"] = applicable
    return out


def _schema_pairwise_deltas(
    *,
    reference_label: str,
    candidate_label: str,
    summaries: dict[str, dict],
    schema: EvalSchema,
) -> list[dict]:
    ref = summaries.get(reference_label) or {}
    cand = summaries.get(candidate_label) or {}
    metric = schema.primary_metric
    row: dict = {
        "comparison": f"{candidate_label} vs {reference_label}",
        f"delta_{metric}": round(cand.get(metric, 0.0) - ref.get(metric, 0.0), 4),
    }
    for dim in schema.dimensions:
        key = f"{dim.key}_pass_rate"
        row[f"delta_{dim.key}"] = round(cand.get(key, 0.0) - ref.get(key, 0.0), 4)
    return [row]


def _write_schema_eval_round_summary(
    out_dir: Path,
    *,
    reference_rows: list[dict],
    candidate_rows: list[dict],
    reference_label: str,
    candidate_label: str,
    schema: EvalSchema,
) -> None:
    all_rows = {reference_label: reference_rows, candidate_label: candidate_rows}
    summaries = {
        label: _summarize_schema_eval(label, rows, schema)
        for label, rows in all_rows.items()
    }
    pairwise = _schema_pairwise_deltas(
        reference_label=reference_label,
        candidate_label=candidate_label,
        summaries=summaries,
        schema=schema,
    )
    write_json(out_dir / "comparison_summary.json", {
        "groups": summaries,
        "pairwise_deltas": pairwise,
    })

    metric = schema.primary_metric
    metric_label = schema.primary_metric_label or metric
    dim_cols = [d.label for d in schema.dimensions]
    lines = [
        f"# 评估汇总（{metric_label}）\n",
        f"\n> 主指标：`{metric}`（字段 `{schema.score_field}`）\n",
        "\n## 各轮对比\n\n",
        "| Label | Cases | " + metric_label + " | " + " | ".join(dim_cols) + " |\n",
        "|---|---:|---:|" + "|".join(["---:"] * len(dim_cols)) + "|\n",
    ]
    for label in (reference_label, candidate_label):
        s = summaries[label]
        cells = [
            label,
            str(s.get("total_cases", 0)),
            _format_metric_display(metric, s.get(metric, 0.0)),
        ]
        for dim in schema.dimensions:
            rate = s.get(f"{dim.key}_pass_rate", 0.0)
            applicable = s.get(f"{dim.key}_applicable_cases")
            if applicable is not None:
                cells.append(f"{rate * 100:.1f}% (n={applicable})")
            else:
                cells.append(f"{rate * 100:.1f}%")
        lines.append("| " + " | ".join(cells) + " |\n")

    if pairwise:
        delta = pairwise[0]
        lines.append(f"\n## vs {reference_label}\n\n")
        lines.append("| vs | Δ" + metric_label + " | " + " | ".join(f"Δ{d.label}" for d in schema.dimensions) + " |\n")
        lines.append("|---:|---:|" + "|".join(["---:"] * len(schema.dimensions)) + "|\n")
        delta_cells = [
            candidate_label,
            _format_metric_delta(metric, delta.get(f"delta_{metric}", 0.0)),
        ]
        for dim in schema.dimensions:
            delta_cells.append(f"{delta.get(f'delta_{dim.key}', 0.0):+.1%}")
        lines.append("| " + " | ".join(delta_cells) + " |\n")

    write_text(out_dir / "comparison_summary.md", "".join(lines))
    print(f"  评估摘要已写入 {out_dir / 'comparison_summary.md'}")


def _write_eval_round_summary(
    out_dir: Path,
    *,
    reference_rows: list[dict],
    candidate_rows: list[dict],
    reference_label: str,
    candidate_label: str,
    schema: EvalSchema,
    score_threshold: float = FALLBACK_BADCASE_THRESHOLD,
) -> None:
    if not _is_legacy_order_eval_schema(schema):
        _write_schema_eval_round_summary(
            out_dir,
            reference_rows=reference_rows,
            candidate_rows=candidate_rows,
            reference_label=reference_label,
            candidate_label=candidate_label,
            schema=schema,
        )
        return
    all_rows = {reference_label: reference_rows, candidate_label: candidate_rows}
    summaries = {label: summarize(label, rows) for label, rows in all_rows.items()}
    write_json(out_dir / "comparison_summary.json", {"groups": summaries})
    write_md(
        summaries,
        out_dir / "comparison_summary.md",
        all_rows,
        reference_heading=reference_label,
        md_detail_max_final=score_threshold,
    )
    print(f"  评估摘要已写入 {out_dir / 'comparison_summary.md'}")


# ── 配置解析 ─────────────────────────────────────────────────────────────

def resolve_rule_context(args: argparse.Namespace) -> tuple[str, bool]:
    """解析 rule context；仅当用户显式传入 --rule-context 时启用。"""
    custom = getattr(args, "rule_context", None)
    if not isinstance(custom, str) or not custom.strip():
        return "", False
    p = Path(custom.strip())
    if p.is_file():
        return p.read_text(encoding="utf-8"), True
    return custom.strip(), True


def should_keep_prompt(
    candidate: BenchmarkStats,
    *,
    reference: BenchmarkStats,
    schema: EvalSchema,
) -> tuple[bool, str]:
    if candidate.total_cases == 0:
        return False, "候选评测为空"

    label = schema.primary_metric_label or schema.primary_metric
    ref_val = reference.primary_value
    cand_val = candidate.primary_value

    if cand_val > ref_val:
        return True, f"{label} 提升 {cand_val - ref_val:+.4f} ({ref_val:.4f} -> {cand_val:.4f})"
    return False, f"{label} 未提升 ({ref_val:.4f} -> {cand_val:.4f})"


def _metric_meta(schema: EvalSchema) -> dict:
    return {
        "primary_metric": schema.primary_metric,
        "primary_metric_label": schema.primary_metric_label,
        "score_field": schema.score_field,
    }


def _metric_snapshot(
    value: float,
    *,
    schema: EvalSchema,
    total_cases: Optional[int] = None,
) -> dict:
    out = {schema.primary_metric: value}
    if total_cases is not None:
        out["total_cases"] = total_cases
    return out


def _round_metric_record(
    *,
    schema: EvalSchema,
    previous_value: float,
    candidate_value: Optional[float] = None,
) -> dict:
    metric = schema.primary_metric
    out = {f"previous_{metric}": previous_value}
    if candidate_value is not None:
        out[f"candidate_{metric}"] = candidate_value
        out[f"{metric}_delta"] = round(candidate_value - previous_value, 4)
    return out


def _slim_badcase_gate_stats(stats: dict, schema: EvalSchema) -> dict:
    metric = schema.primary_metric
    return {
        "total": stats.get("total", 0),
        "passed_cases": stats.get("passed", 0),
        metric: stats.get("primary_value", stats.get(metric, stats.get("pass_rate", 0.0))),
    }


def _build_badcase_gate_record(
    *,
    passed: bool,
    reason: str,
    min_pass_rate: float,
    stats: dict,
    schema: EvalSchema,
) -> dict:
    return {
        "passed": passed,
        "reason": reason,
        "min_pass_rate": min_pass_rate,
        **_slim_badcase_gate_stats(stats, schema),
    }


def badcase_pass_stats(rows: list[dict], *, schema: EvalSchema) -> dict:
    if not rows:
        return {
            "total": 0,
            "passed": 0,
            "pass_rate": 0.0,
            "mean_final_score_10": 0.0,
            "primary_value": 0.0,
        }
    passed = sum(1 for r in rows if _row_passed(r, schema))
    finals = [_final_score(r, schema) for r in rows]
    n = len(rows)
    return {
        "total": n,
        "passed": passed,
        "pass_rate": round(passed / n, 4),
        "mean_final_score_10": round(sum(finals) / n, 3),
        "primary_value": _compute_primary_value(rows, schema),
    }


def select_best_checkpoint(
    baseline: PromptCheckpoint,
    round_results: list[RoundResult],
    *,
    schema: EvalSchema,
) -> PromptCheckpoint:
    """从 baseline 及全部已完成全量验证的轮次中，选取主指标 primary_value 最优者。"""
    best = baseline
    best_score = baseline.primary_value
    for result in round_results:
        if (
            result.final_eval_path is None
            or result.candidate_primary_value is None
        ):
            continue
        score = result.candidate_primary_value
        if score > best_score:
            best_score = score
            best = PromptCheckpoint(
                prompt=result.new_prompt,
                eval_rows=load_eval_jsonl(result.final_eval_path),
                pass_rate=result.candidate_pass_rate or 0.0,
                mean_score=result.candidate_score or 0.0,
                primary_value=result.candidate_primary_value,
                primary_metric=schema.primary_metric,
                source=f"round_{result.round_num:02d}",
            )
    return best


def rollback_reason(result: RoundResult) -> str:
    if result.no_badcases:
        return "no_badcases"
    if not result.badcase_gate_passed:
        return "badcase_gate_failed"
    if result.candidate_score is not None and not result.accepted:
        return "no_improvement"
    return "unknown"


def passes_badcase_gate(
    rows: list[dict],
    *,
    min_pass_rate: float,
    schema: EvalSchema,
) -> tuple[bool, str, dict]:
    stats = badcase_pass_stats(rows, schema=schema)
    rate = stats["pass_rate"]
    threshold = schema.pass_threshold
    if rate >= min_pass_rate:
        return (
            True,
            f"badcase 通过率 {rate:.1%}（{stats['passed']}/{stats['total']}）>= {min_pass_rate:.0%}",
            stats,
        )
    return (
        False,
        f"badcase 通过率 {rate:.1%}（{stats['passed']}/{stats['total']}）低于 {min_pass_rate:.0%}，"
        f"需主指标达标样本占比不低于 {min_pass_rate:.0%}（阈值={threshold}）",
        stats,
    )


# ── 可插拔评估执行器（config.yaml eval_runner 段）────────────────────────

EvalStage = Literal["badcase_validate", "final_validate"]


@dataclass(frozen=True)
class EvalRunnerConfig:
    """评估插件配置（config.yaml eval_runner 段）。"""

    script: str
    args: tuple[str, ...]
    env: dict[str, str] = field(default_factory=dict)
    eval_jsonl: str = "{system_prompt_dir}/run_eval_*.jsonl"
    badcase_args: Optional[tuple[str, ...]] = None
    final_args: Optional[tuple[str, ...]] = None

    @classmethod
    def from_yaml_section(cls, raw: Any) -> "EvalRunnerConfig":
        if not isinstance(raw, dict):
            raise ValueError("eval_runner 须为 YAML 映射")

        def _args(key: str) -> tuple[str, ...]:
            val = raw.get(key)
            if val is None:
                return ()
            if isinstance(val, list):
                return tuple(str(x) for x in val)
            if isinstance(val, str) and val.strip():
                return (val.strip(),)
            return ()

        script = str(raw.get("script") or raw.get("command") or "").strip()
        args = _args("args")
        if not script and not args:
            raise ValueError("eval_runner 须配置 script/command 或 args")

        env_raw = raw.get("env") or {}
        env = {str(k): str(v) for k, v in env_raw.items()} if isinstance(env_raw, dict) else {}

        badcase_section = raw.get("badcase_validate")
        final_section = raw.get("final_validate")
        badcase_args = None
        final_args = None
        if isinstance(badcase_section, dict) and badcase_section.get("args") is not None:
            badcase_args = _args_from_value(badcase_section.get("args"))
        if isinstance(final_section, dict) and final_section.get("args") is not None:
            final_args = _args_from_value(final_section.get("args"))

        eval_jsonl = str(raw.get("eval_jsonl") or cls.eval_jsonl).strip()
        if not eval_jsonl:
            raise ValueError("eval_runner.eval_jsonl 不能为空")

        return cls(
            script=script,
            args=args,
            env=env,
            eval_jsonl=eval_jsonl,
            badcase_args=badcase_args,
            final_args=final_args,
        )


def _args_from_value(val: Any) -> tuple[str, ...]:
    if isinstance(val, list):
        return tuple(str(x) for x in val)
    if isinstance(val, str) and val.strip():
        return (val.strip(),)
    return ()


def substitute_template(text: str, ctx: dict[str, str]) -> str:
    out = str(text)
    for key, val in ctx.items():
        out = out.replace("{" + key + "}", val)
    return out


def resolve_eval_runner_config(cfg: Optional[dict]) -> EvalRunnerConfig:
    if not cfg or not isinstance(cfg.get("eval_runner"), dict):
        raise ValueError("config.yaml 须包含 eval_runner 段（评估插件配置）")
    return EvalRunnerConfig.from_yaml_section(cfg["eval_runner"])


@dataclass
class EvalRunContext:
    stage: EvalStage
    system_prompt: str
    stage_dir: Path
    data_source_path: str
    runner: EvalRunnerConfig
    badcase_benchmark_rows: Optional[list[dict]] = None


def _runner_args_for_stage(runner: EvalRunnerConfig, stage: EvalStage) -> tuple[str, ...]:
    if stage == "badcase_validate" and runner.badcase_args is not None:
        return runner.badcase_args
    if stage == "final_validate" and runner.final_args is not None:
        return runner.final_args
    return runner.args


def _resolve_eval_jsonl_path(pattern: str, ctx: dict[str, str]) -> Path:
    resolved = substitute_template(pattern, ctx)
    p = Path(resolved)
    if p.is_file():
        return p.resolve()
    if any(ch in resolved for ch in "*?[]"):
        parent = p.parent if p.parent.is_dir() else _REPO_ROOT
        matches = sorted(parent.glob(p.name))
        if matches:
            return matches[-1].resolve()
    raise FileNotFoundError(f"评估脚本未产出 eval jsonl: {resolved}")


def run_evaluation(ctx: EvalRunContext) -> tuple[Path, list[dict]]:
    """调用评估插件；每轮仅替换待评估数据与 system prompt。"""
    ctx.stage_dir.mkdir(parents=True, exist_ok=True)
    prompt_path = ctx.stage_dir / "system_prompt_eval.txt"
    write_text(prompt_path, ctx.system_prompt)

    if ctx.stage == "badcase_validate":
        if not ctx.badcase_benchmark_rows:
            raise ValueError("badcase_validate 需要 badcase_benchmark_rows")
        input_jsonl = ctx.stage_dir / "input_badcase_benchmark.jsonl"
        write_jsonl(input_jsonl, ctx.badcase_benchmark_rows)
        print(f"  [eval] badcase 输入 {len(ctx.badcase_benchmark_rows)} 条 → {input_jsonl.name}")
    else:
        input_jsonl = Path(ctx.data_source_path)
        if not input_jsonl.is_file():
            raise FileNotFoundError(f"全量 data_source 不存在: {input_jsonl}")
        print(f"  [eval] 全量输入 ← {input_jsonl}")

    template_ctx = {
        "repo_root": str(_REPO_ROOT),
        "input_jsonl": str(input_jsonl.resolve()),
        "system_prompt": str(prompt_path.resolve()),
        "system_prompt_dir": str(prompt_path.parent.resolve()),
        "stage": ctx.stage,
    }

    stage_args = _runner_args_for_stage(ctx.runner, ctx.stage)
    argv: list[str] = []
    if ctx.runner.script:
        argv.extend(shlex.split(substitute_template(ctx.runner.script, template_ctx)))
    for arg in stage_args:
        argv.append(substitute_template(arg, template_ctx))
    if not argv:
        raise ValueError("eval_runner 未生成可执行命令")

    env = {**os.environ, **ctx.runner.env}
    for k, v in list(env.items()):
        if "{" in v and "}" in v:
            env[k] = substitute_template(v, template_ctx)

    manifest_path = ctx.stage_dir / "eval_runner_manifest.json"
    write_json(manifest_path, {
        "stage": ctx.stage,
        "argv": argv,
        "input_jsonl": str(input_jsonl.resolve()),
        "system_prompt": str(prompt_path.resolve()),
        "eval_jsonl_pattern": ctx.runner.eval_jsonl,
    })

    print(f"  [eval] 插件 ({ctx.stage}): {' '.join(argv)}")
    subprocess.run(argv, check=True, cwd=str(_REPO_ROOT), env=env)

    eval_path = _resolve_eval_jsonl_path(ctx.runner.eval_jsonl, template_ctx)
    eval_rows = load_eval_jsonl(eval_path)
    print(f"  [eval] 插件产出 {len(eval_rows)} 条 → {eval_path}")
    return eval_path, eval_rows


# ── 主流程 ───────────────────────────────────────────────────────────────

def should_stop_iteration(*, round_num: int, max_rounds: int) -> bool:
    """迭代仅在达到最大轮数（或外部错误）时停止。"""
    return round_num >= max_rounds


def _round_work_dir(out_root: Path, round_num: int) -> Path:
    return out_root / f"round_{round_num:02d}"


def _run_optimization_round(
    *,
    args: argparse.Namespace,
    work_dir: Path,
    out_root: Path,
    round_num: int,
    system_prompt: str,
    baseline_stats: BenchmarkStats,
    previous_score: float,
    previous_pass_rate: float = 0.0,
    previous_primary_value: float = 0.0,
    previous_label: str = "baseline",
    rule_context: str,
    schema: EvalSchema,
    eval_path: Path,
    system_prompt_path: Path,
    global_manifest: dict,
    integrator: Integrator,
    optimizer: PromptOptimizer,
    eval_runner: EvalRunnerConfig,
    data_source_path: str,
    collect_eval_rows: Optional[list[dict]] = None,
    write_global_baseline: bool = False,
) -> tuple[int, RoundResult]:
    work_dir.mkdir(parents=True, exist_ok=True)
    manifest = load_manifest(work_dir)
    round_prefix = f"[round {round_num}] " if round_num > 0 else ""

    integrator_dir = work_dir / "integrator"
    integrator_dir.mkdir(parents=True, exist_ok=True)

    per_sample_all: dict[str, list[dict]] = {d.key: [] for d in schema.dimensions}
    group_merged: dict[str, str] = {}

    write_text(work_dir / "system_prompt_input.txt", system_prompt)

    # ── 1 collect ────────────────────────────────────────────────────────
    print(
        f"{round_prefix}=== [1/7] collect — 收集 badcase "
        f"(threshold={schema.pass_threshold}, 主指标={schema.primary_metric_label}) ==="
    )
    all_eval_rows = collect_eval_rows if collect_eval_rows is not None else load_eval_jsonl(eval_path)
    if write_global_baseline:
        write_text(out_root / "system_prompt_baseline.txt", system_prompt)
        write_json(
            out_root / "baseline_stats.json",
            {**_metric_meta(schema), **_metric_snapshot(
                baseline_stats.primary_value,
                schema=schema,
                total_cases=baseline_stats.total_cases,
            )},
        )
        write_json(out_root / "eval_schema.json", schema.to_dict())
        global_manifest.update({
            "eval_jsonl": str(eval_path.resolve()),
            "data_source": data_source_path,
            "badcases_threshold": schema.pass_threshold,
            "badcases_threshold_cli": args.badcases_threshold,
            "baseline_system_prompt_source": str(system_prompt_path.resolve()),
            "max_rounds": args.max_rounds,
            "model": llm_model_key(getattr(args, "_config", {}) or {}),
            "eval_schema": schema.to_dict(),
            "eval_runner": {
                "script": eval_runner.script,
                "eval_jsonl": eval_runner.eval_jsonl,
            },
        })
        if getattr(args, "_config_path", None):
            global_manifest["config"] = args._config_path
        if args.data_source:
            global_manifest["data_source_cli"] = args.data_source
        global_manifest["badcase_pass_rate"] = args.badcase_pass_rate
        save_manifest(out_root, global_manifest)

    annotated, groups = BadcaseCollector.collect(all_eval_rows, schema=schema)
    if not annotated:
        print(f"{round_prefix}无 badcase，本轮结束。")
        return 0, RoundResult(
            round_num=round_num,
            work_dir=work_dir,
            previous_score=previous_score,
            previous_pass_rate=previous_pass_rate,
            previous_primary_value=previous_primary_value,
            new_prompt=system_prompt,
            no_badcases=True,
        )

    group_summary = {d.key: len(groups.get(d.key, [])) for d in schema.dimensions}
    print(f"{round_prefix}badcases={len(annotated)} 分组: {group_summary}")

    write_jsonl(work_dir / "badcases_full.jsonl", [a.row for a in annotated])
    write_jsonl(
        work_dir / "badcases_annotated.jsonl",
        [
            {
                "trace_id": a.row.get("trace_id"),
                "sample_score": _final_score(a.row, schema),
                "worst_dimension": a.worst_dimension,
                "dimension_scores": a.dimension_scores,
                "driver_question": _driver_input_text(a.row, schema),
            }
            for a in annotated
        ],
    )
    manifest["round_num"] = round_num
    manifest["previous_label"] = previous_label
    manifest.update(_round_metric_record(
        schema=schema,
        previous_value=previous_primary_value,
    ))
    save_manifest(work_dir, manifest)

    # ── 2 per_sample ─────────────────────────────────────────────────────
    print(f"\n{round_prefix}=== [2/7] per_sample — 单样本修改建议 ===")
    for dim in schema.dimensions:
        items = groups.get(dim.key, [])
        cache = integrator_dir / f"per_sample_{dim.key}.json"
        if not items:
            per_sample_all[dim.key] = []
            write_json(cache, [])
            print(f"  [{dim.label}] 0 个样本")
            continue
        print(f"  [{dim.label}] {len(items)} 个样本 → 单样本建议 (workers={args.workers})...")
        per_sample = run_per_sample_parallel(
            integrator,
            system_prompt=system_prompt,
            items=items,
            dimension=dim,
            workers=args.workers,
        )
        per_sample_all[dim.key] = per_sample
        write_json(cache, per_sample)
    save_manifest(work_dir, manifest)

    # ── 3 group_merge ────────────────────────────────────────────────────
    print(f"\n{round_prefix}=== [3/7] group_merge — 组内整合 ===")
    for dim in schema.dimensions:
        cache = integrator_dir / f"group_merged_{dim.key}.txt"
        per_sample = per_sample_all.get(dim.key, [])
        if not per_sample:
            group_merged[dim.key] = empty_group_merged_text()
            write_text(cache, group_merged[dim.key])
            print(f"  [{dim.label}] 无样本")
            continue
        print(f"  [{dim.label}] 整合 {len(per_sample)} 条建议...")
        merged = integrator.merge_group_suggestions(dimension=dim, per_sample_suggestions=per_sample)
        group_merged[dim.key] = merged
        write_text(cache, merged)
    save_manifest(work_dir, manifest)

    # ── 4 aggregate ────────────────────────────────────────────────────
    plan_path = integrator_dir / "modification_plan.txt"
    agg_desc = "各维度聚合" + (" + 业务规则" if integrator.has_rule_context else "")
    print(f"\n{round_prefix}=== [4/7] aggregate — {agg_desc} ===")
    modification_plan = integrator.aggregate(
        system_prompt=system_prompt,
        rule_context=rule_context,
        group_suggestions=group_merged,
    )
    write_text(plan_path, modification_plan)
    print(f"  修改方案已写入 {plan_path}")
    save_manifest(work_dir, manifest)

    # ── 5 optimize ─────────────────────────────────────────────────────
    candidate_path = work_dir / "system_prompt_candidate.txt"
    print(f"\n{round_prefix}=== [5/7] optimize — 局部修订 system prompt ===")
    new_prompt = optimizer.apply(system_prompt=system_prompt, modification_plan=modification_plan)
    write_text(candidate_path, new_prompt)
    save_manifest(work_dir, manifest)

    # ── 6 badcase_validate ─────────────────────────────────────────────
    previous_eval_rows, previous_compare_label = _resolve_previous_eval_rows(
        previous_label=previous_label,
        eval_path=eval_path,
        collect_eval_rows=collect_eval_rows,
        max_cases=args.max_cases,
    )
    previous_stats = compute_stats(previous_eval_rows, schema=schema)

    badcase_gate_passed = False
    badcase_gate_reason = ""
    badcase_gate_stats: dict = {}
    badcase_dir = work_dir / "badcase_validation"
    badcase_gate_path = work_dir / "badcase_gate.json"

    badcase_benchmark_rows = [a.row for a in annotated]

    print(
        f"\n{round_prefix}=== [6/7] badcase_validate — 评估插件 "
        f"(通过率须 >= {args.badcase_pass_rate:.0%}) ==="
    )

    bc_eval_path, badcase_eval_rows = run_evaluation(
        EvalRunContext(
            stage="badcase_validate",
            system_prompt=new_prompt,
            stage_dir=badcase_dir,
            data_source_path=data_source_path,
            runner=eval_runner,
            badcase_benchmark_rows=badcase_benchmark_rows,
        )
    )

    badcase_gate_passed, badcase_gate_reason, badcase_gate_stats = passes_badcase_gate(
        badcase_eval_rows,
        min_pass_rate=args.badcase_pass_rate,
        schema=schema,
    )
    gate_record = _build_badcase_gate_record(
        passed=badcase_gate_passed,
        reason=badcase_gate_reason,
        min_pass_rate=args.badcase_pass_rate,
        stats=badcase_gate_stats,
        schema=schema,
    )
    write_json(badcase_gate_path, {**_metric_meta(schema), **gate_record})
    print(f"  {badcase_gate_reason}")
    save_manifest(work_dir, manifest)

    if not badcase_gate_passed:
        decision = {
            "accepted": False,
            "reason": badcase_gate_reason,
            "stage": "badcase_validate",
            "round_num": round_num,
            "previous_label": previous_compare_label,
            **_metric_meta(schema),
            **_round_metric_record(schema=schema, previous_value=previous_primary_value),
            "badcase_gate": gate_record,
            "badcase_count": len(annotated),
        }
        write_json(work_dir / "decision.json", decision)
        write_text(work_dir / "system_prompt_rejected.txt", new_prompt)
        print(f"\n{round_prefix}[SKIP] 未通过 badcase 门槛，跳过全量验证")
        print(json.dumps(decision, ensure_ascii=False, indent=2))
        return 2, RoundResult(
            round_num=round_num,
            work_dir=work_dir,
            previous_score=previous_score,
            previous_pass_rate=previous_pass_rate,
            previous_primary_value=previous_primary_value,
            new_prompt=new_prompt,
            badcase_gate_passed=False,
            decision=decision,
        )

    # ── 7 validate ─────────────────────────────────────────────────────
    print(f"\n{round_prefix}=== [7/7] validate — 全量 benchmark（评估插件）===")

    final_dir = work_dir / "final_validation"

    eval_path_out, final_eval_rows = run_evaluation(
        EvalRunContext(
            stage="final_validate",
            system_prompt=new_prompt,
            stage_dir=final_dir,
            data_source_path=data_source_path,
            runner=eval_runner,
        )
    )

    candidate_label = f"round_{round_num:02d}" if round_num > 0 else "candidate"

    _write_eval_round_summary(
        final_dir,
        reference_rows=previous_eval_rows,
        candidate_rows=final_eval_rows,
        reference_label=previous_compare_label,
        candidate_label=candidate_label,
        schema=schema,
        score_threshold=schema.pass_threshold,
    )

    candidate_stats = compute_stats(final_eval_rows, schema=schema)
    keep, reason = should_keep_prompt(
        candidate_stats,
        reference=previous_stats,
        schema=schema,
    )
    decision = {
        "accepted": keep,
        "reason": reason,
        "stage": "validate",
        "round_num": round_num,
        "previous_label": previous_compare_label,
        **_metric_meta(schema),
        **_round_metric_record(
            schema=schema,
            previous_value=previous_primary_value,
            candidate_value=candidate_stats.primary_value,
        ),
        "badcase_gate": gate_record,
        "badcase_count": len(annotated),
    }
    write_json(work_dir / "decision.json", decision)

    if keep:
        write_text(work_dir / "system_prompt_optimized.txt", new_prompt)
        print(f"\n{round_prefix}[OK] 提示词已保留: {work_dir / 'system_prompt_optimized.txt'}")
    else:
        write_text(work_dir / "system_prompt_rejected.txt", new_prompt)
        print(f"\n{round_prefix}[SKIP] 提示词未保留（相对 {previous_compare_label}：{reason}）")

    save_manifest(work_dir, manifest)
    print(json.dumps(decision, ensure_ascii=False, indent=2))
    return 0, RoundResult(
        round_num=round_num,
        work_dir=work_dir,
        previous_score=previous_score,
        previous_pass_rate=previous_pass_rate,
        previous_primary_value=previous_primary_value,
        candidate_score=candidate_stats.mean_final_score_10,
        candidate_pass_rate=candidate_stats.score_pass_rate,
        candidate_primary_value=candidate_stats.primary_value,
        new_prompt=new_prompt,
        badcase_gate_passed=True,
        accepted=keep,
        decision=decision,
        final_eval_path=eval_path_out,
    )


def _write_iteration_summary(
    out_root: Path,
    *,
    round_results: list[RoundResult],
    baseline_checkpoint: PromptCheckpoint,
    schema: EvalSchema,
    stop_reason: str,
    max_rounds: int,
) -> None:
    best = select_best_checkpoint(baseline_checkpoint, round_results, schema=schema)
    metric = schema.primary_metric
    metric_label = schema.primary_metric_label or metric
    accepted_rounds = [r for r in round_results if r.accepted]

    summary = {
        "max_rounds": max_rounds,
        "completed_rounds": len(round_results),
        "accepted_rounds": len(accepted_rounds),
        "stop_reason": stop_reason,
        **_metric_meta(schema),
        f"baseline_{metric}": baseline_checkpoint.primary_value,
        "best_source": best.source,
        f"best_{metric}": best.primary_value,
        "rounds": [],
    }
    for result in round_results:
        round_entry: dict = {
            "round_num": result.round_num,
            "accepted": result.accepted,
            "badcase_gate_passed": result.badcase_gate_passed,
            "no_badcases": result.no_badcases,
            "previous_label": (result.decision or {}).get("previous_label", ""),
            f"previous_{metric}": result.previous_primary_value,
        }
        if result.candidate_primary_value is not None:
            round_entry[f"candidate_{metric}"] = result.candidate_primary_value
            round_entry[f"{metric}_delta"] = round(
                result.candidate_primary_value - result.previous_primary_value, 4
            )
        summary["rounds"].append(round_entry)

    if best.source == "baseline":
        print(
            f"\n[迭代完成] 无轮次超过 baseline，保持 {best.source} "
            f"（{metric_label}={best.primary_value:.4f}）"
        )
    else:
        round_num = int(best.source.split("_", 1)[1])
        summary["best_round"] = round_num
        write_text(out_root / "system_prompt_optimized.txt", best.prompt)
        summary["best_prompt_path"] = str((out_root / "system_prompt_optimized.txt").resolve())
        print(
            f"\n[迭代完成] 历史最优 {best.source}，"
            f"{metric_label}={best.primary_value:.4f} "
            f"(baseline {metric_label}={baseline_checkpoint.primary_value:.4f})"
        )
    write_json(out_root / "iteration_summary.json", summary)


def parse_badcases_threshold(raw: Optional[str]) -> Optional[float]:
    """None 表示 auto：extract 步骤按 eval 分布推断；run 步骤回退 schema 文件或默认 6.0。"""
    if raw is None:
        return None
    text = str(raw).strip().lower()
    if not text or text == "auto":
        return None
    return float(text)


def run_extract_eval_schema(args: argparse.Namespace) -> int:
    """前置步骤：LLM 从 eval jsonl 提取评测结构并写出 JSON。"""
    cfg = getattr(args, "_config", None)
    if not cfg:
        print("内部错误: config 未加载", file=sys.stderr)
        return 1
    if not args.eval_jsonl:
        print("--eval-jsonl 为必填", file=sys.stderr)
        return 1
    if not getattr(args, "schema_output", None):
        print("--schema-output 为必填（extract 步骤须显式指定输出文件）", file=sys.stderr)
        return 1
    eval_path = Path(args.eval_jsonl)
    if not eval_path.is_file():
        print(f"eval jsonl not found: {eval_path}", file=sys.stderr)
        return 1

    eval_rows = load_eval_jsonl(eval_path)
    schema_llm = LLMCaller(
        resolve_schema_llm(cfg),
        temperature=llm_temperature(cfg),
        max_tokens=llm_max_tokens(cfg),
        enable_thinking=llm_enable_thinking(cfg),
    )
    threshold_override = parse_badcases_threshold(args.badcases_threshold)
    try:
        schema = extract_eval_schema_llm(eval_rows, threshold=threshold_override, llm=schema_llm)
    except (ValueError, RuntimeError) as exc:
        print(f"[ERROR] eval schema 提取失败: {exc}", file=sys.stderr)
        return 1

    out_path = Path(args.schema_output)
    save_eval_schema(schema, out_path)
    print(f"[schema] 已写入 {out_path}")
    return 0


def run_autoprompt(args: argparse.Namespace) -> int:
    cfg = getattr(args, "_config", None)
    if not cfg:
        print("内部错误: config 未加载", file=sys.stderr)
        return 1
    try:
        eval_runner = resolve_eval_runner_config(cfg)
    except ValueError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    if not args.eval_jsonl:
        print("--eval-jsonl 为必填", file=sys.stderr)
        return 1
    eval_path = resolve_repo_path(args.eval_jsonl)
    if not eval_path.is_file():
        print(f"eval jsonl not found: {eval_path}", file=sys.stderr)
        return 1

    rule_context, has_rule_context = resolve_rule_context(args)

    out_root = resolve_repo_path(args.output_dir) if args.output_dir else default_autoprompt_out_root()
    out_root.mkdir(parents=True, exist_ok=True)
    system_prompt_path = config_resolve_system_prompt_path(cfg, getattr(args, "system_prompt", None))
    system_prompt = system_prompt_path.read_text(encoding="utf-8")
    manifest = load_manifest(out_root)
    eval_rows = load_eval_jsonl(eval_path)

    if not getattr(args, "eval_schema", None):
        print(
            "--eval-schema 为必填（用户上传配置，或先运行 extract-schema 前置步骤生成）",
            file=sys.stderr,
        )
        return 1
    schema_config = resolve_repo_path(args.eval_schema)
    threshold_override = parse_badcases_threshold(args.badcases_threshold)
    try:
        schema = load_eval_schema_from_config(schema_config, threshold=threshold_override)
    except (ValueError, RuntimeError, FileNotFoundError) as exc:
        print(f"[ERROR] eval schema 加载失败: {exc}", file=sys.stderr)
        return 1
    baseline_stats = compute_stats(eval_rows, schema=schema)

    data_source_path = config_resolve_data_source_path(cfg, args.data_source)

    max_rounds = max(1, int(args.max_rounds))
    use_iteration = max_rounds > 1

    model = llm_model_key(cfg)
    max_tokens = llm_max_tokens(cfg)
    print(f"[autoprompt] model={model}（见 config.yaml → llm.models.{model}）")
    enable_thinking = llm_enable_thinking(cfg)
    integrator_llm = LLMCaller(
        resolve_autoprompt_llm(cfg),
        temperature=llm_temperature(cfg),
        max_tokens=max_tokens,
        enable_thinking=enable_thinking,
    )
    optimizer_llm = LLMCaller(
        resolve_autoprompt_llm(cfg),
        temperature=llm_temperature(cfg),
        max_tokens=max_tokens,
        enable_thinking=enable_thinking,
    )
    integrator = Integrator(integrator_llm, schema=schema, has_rule_context=has_rule_context)
    optimizer = PromptOptimizer(optimizer_llm, has_rule_context=has_rule_context)

    round_kwargs = dict(
        args=args,
        out_root=out_root,
        rule_context=rule_context,
        schema=schema,
        eval_path=eval_path,
        system_prompt_path=system_prompt_path,
        global_manifest=manifest,
        integrator=integrator,
        optimizer=optimizer,
        eval_runner=eval_runner,
        data_source_path=data_source_path,
        baseline_stats=baseline_stats,
    )

    if not use_iteration:
        work_dir = out_root
        code, result = _run_optimization_round(
            **round_kwargs,
            work_dir=work_dir,
            round_num=0,
            system_prompt=system_prompt,
            previous_score=baseline_stats.mean_final_score_10,
            previous_pass_rate=baseline_stats.score_pass_rate,
            previous_primary_value=baseline_stats.primary_value,
            previous_label="baseline",
            write_global_baseline=True,
        )
        if result.no_badcases:
            return 0
        if code == 1:
            return 1
        if code == 2:
            return 2
        if not result.accepted:
            return 2
        return 0

    manifest["max_rounds"] = max_rounds
    save_manifest(out_root, manifest)

    current_prompt = system_prompt
    previous_score = baseline_stats.mean_final_score_10
    previous_pass_rate = baseline_stats.score_pass_rate
    previous_primary_value = baseline_stats.primary_value
    # system_prompt_input 的实际来源（接受后为本轮，回滚后为历史最优 source）
    previous_label = "baseline"
    collect_eval_rows: Optional[list[dict]] = eval_rows
    round_results: list[RoundResult] = []
    stop_reason = "max_rounds_reached"
    baseline_checkpoint = PromptCheckpoint(
        prompt=current_prompt,
        eval_rows=collect_eval_rows,
        pass_rate=previous_pass_rate,
        mean_score=previous_score,
        primary_value=previous_primary_value,
        primary_metric=schema.primary_metric,
        source="baseline",
    )

    for round_num in range(1, max_rounds + 1):
        work_dir = _round_work_dir(out_root, round_num)
        print(f"\n{'=' * 60}\n=== 迭代轮次 {round_num}/{max_rounds} ===\n{'=' * 60}")
        print(f"[input source] system_prompt_input 来自 {previous_label}")

        code, result = _run_optimization_round(
            **round_kwargs,
            work_dir=work_dir,
            round_num=round_num,
            system_prompt=current_prompt,
            previous_score=previous_score,
            previous_pass_rate=previous_pass_rate,
            previous_primary_value=previous_primary_value,
            previous_label=previous_label,
            collect_eval_rows=collect_eval_rows,
            write_global_baseline=(round_num == 1),
        )
        round_results.append(result)
        manifest.setdefault("completed_rounds", [])
        if round_num not in manifest["completed_rounds"]:
            manifest["completed_rounds"].append(round_num)
        manifest["last_completed_round"] = round_num
        save_manifest(out_root, manifest)

        if code == 1:
            stop_reason = "error"
            break

        if should_stop_iteration(round_num=round_num, max_rounds=max_rounds):
            break

        if (
            result.accepted
            and result.badcase_gate_passed
            and not result.no_badcases
            and result.final_eval_path is not None
        ):
            current_prompt = result.new_prompt
            previous_score = result.candidate_score or previous_score
            previous_pass_rate = result.candidate_pass_rate or previous_pass_rate
            previous_primary_value = result.candidate_primary_value or previous_primary_value
            previous_label = f"round_{round_num:02d}"
            collect_eval_rows = load_eval_jsonl(result.final_eval_path)
            metric_label = schema.primary_metric_label or schema.primary_metric
            print(
                f"\n[迭代推进] round_{round_num:02d} 已接受（{round_num}/{max_rounds}），"
                f"{metric_label} "
                f"{result.previous_primary_value:.4f}->{result.candidate_primary_value:.4f}"
            )
            continue

        reason = rollback_reason(result)
        best = select_best_checkpoint(baseline_checkpoint, round_results, schema=schema)
        best_val = best.primary_value
        metric_label = schema.primary_metric_label or schema.primary_metric
        print(
            f"\n[迭代回滚] round_{round_num:02d}/{max_rounds} 触发 {reason}，"
            f"回滚至历史最优 {best.source}（{metric_label}={best_val:.4f}），"
            f"将以其全量评估结果重新收集 badcase；下一轮为 round_{round_num + 1}"
        )
        current_prompt = best.prompt
        previous_score = best.mean_score
        previous_pass_rate = best.pass_rate
        previous_primary_value = best.primary_value
        previous_label = best.source
        collect_eval_rows = best.eval_rows

    _write_iteration_summary(
        out_root,
        round_results=round_results,
        baseline_checkpoint=baseline_checkpoint,
        schema=schema,
        stop_reason=stop_reason,
        max_rounds=max_rounds,
    )
    manifest["iteration_stopped_reason"] = stop_reason
    save_manifest(out_root, manifest)
    print(f"\n[迭代结束] 共完成 {len(round_results)} 轮，停止原因: {stop_reason}")

    scored = [
        r
        for r in round_results
        if r.candidate_primary_value is not None
    ]
    if not scored:
        return 2 if any(not r.badcase_gate_passed for r in round_results) else 0
    best = max(scored, key=lambda r: r.candidate_primary_value or 0)
    baseline_val = baseline_stats.primary_value
    best_val = best.candidate_primary_value or 0
    return 0 if best_val >= baseline_val else 2


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "autoprompt: badcase 归因 → 整合 → 优化 → 评估插件 → 迭代。"
            "默认读取 config.yaml；schema 可用 --extract-schema-only 前置提取。"
        ),
    )
    parser.add_argument(
        "--config",
        type=str,
        default=None,
        help="autoprompt 配置 YAML（默认 config.yaml）",
    )
    parser.add_argument(
        "--eval-jsonl",
        type=str,
        default=None,
        help="原始评测 jsonl（或 config.yaml baseline.eval_jsonl）",
    )
    parser.add_argument(
        "--extract-schema-only",
        action="store_true",
        help="仅执行前置步骤：LLM 从 eval-jsonl 提取评测结构并写出 JSON，不跑 autoprompt",
    )
    parser.add_argument(
        "--schema-output",
        type=str,
        default=None,
        help="extract 步骤输出路径（extract 时必填，由用户指定）",
    )
    parser.add_argument("--data-source", type=str, default=None)
    parser.add_argument(
        "--system-prompt",
        type=str,
        default=None,
        help="baseline system prompt 文件路径（默认见 config.yaml run.system_prompt_path）",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default=None,
        help="输出/run 目录（默认 output/autoprompt/YYYYMMDD/HHMMSS/）",
    )
    parser.add_argument(
        "--badcases-threshold",
        type=str,
        default=None,
        help=(
            "badcase 分数线（默认 config.yaml run.badcases_threshold）。"
            "auto=extract 时按 eval 分布推断（0-10→6，0-1→0.6；"
            "布尔 passed/correct 无需数值阈值）；run 时回退 schema 文件或 6.0"
        ),
    )
    parser.add_argument(
        "--badcase-pass-rate",
        type=float,
        default=None,
        help="badcase 集通过率门槛（默认 config.yaml run.badcase_pass_rate）",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=None,
        help="并行 workers（默认 config.yaml run.workers）",
    )
    parser.add_argument(
        "--max-cases",
        type=int,
        default=None,
        help="最多处理样本数，0 表示不限制（默认 config.yaml run.max_cases）",
    )
    parser.add_argument(
        "--max-rounds",
        type=int,
        default=None,
        help="最大迭代轮数（默认 config.yaml run.max_rounds）",
    )
    parser.add_argument(
        "--eval-schema",
        type=str,
        default=None,
        help="评测结构配置文件（JSON）。用户上传或 extract 前置步骤产出",
    )
    parser.add_argument(
        "--rule-context",
        type=str,
        default=None,
        help="业务规则文本或文件路径；默认不使用 rule context",
    )
    args = parser.parse_args()

    cfg_path = resolve_repo_path(args.config) if args.config else default_config_path()
    cfg = load_config(cfg_path)
    apply_config_to_args(args, cfg)
    args._config_path = str(cfg_path)  # type: ignore[attr-defined]
    print(f"[config] 已加载 {cfg_path}")

    if args.extract_schema_only:
        if not args.eval_jsonl:
            print("--eval-jsonl 为必填", file=sys.stderr)
            raise SystemExit(1)
        raise SystemExit(run_extract_eval_schema(args))
    if not args.eval_jsonl:
        print("--eval-jsonl 为必填（或通过 config.yaml baseline.eval_jsonl 提供）", file=sys.stderr)
        raise SystemExit(1)
    raise SystemExit(run_autoprompt(args))


if __name__ == "__main__":
    main()
    """
    bash scripts/run_autoprompt.sh
    或编辑 config.yaml 后：
    python3 -m autoprompt --config config.yaml
    """