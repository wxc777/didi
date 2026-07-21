# -*- coding: utf-8 -*-
"""评估报告汇总（兼容旧版 0/1 与新三维 0/1 + tools + content）。"""

from __future__ import annotations

import argparse
import json
import math
from collections import Counter
from pathlib import Path

from autoprompt.critic import (
    compute_final_score_10,
    content_score_10,
    format_pass,
    is_legacy_critic_block,
    passed_by_final,
    tools_score_10,
)


def _norm_trace_id(c: dict) -> str:
    tid = (c.get("trace_id") or "").strip()
    return tid if tid else "__missing_trace_id__"


def _norm_user_input(c: dict) -> str:
    ui = (c.get("user_input") or c.get("driver_question") or "") or ""
    return str(ui).strip()


def _case_ref(c: dict, *, case_index: int) -> dict:
    tid = _norm_trace_id(c)
    ui = _norm_user_input(c)
    ui_display = ui.replace("\n", " ").strip()
    if len(ui_display) > 200:
        ui_display = ui_display[:197] + "..."
    return {"case_index": case_index, "trace_id": tid, "user_input": ui_display}


# Markdown 体量上限（单字段截断，避免极端大行撑爆编辑器）
_MD_PER_MSG = 16000
_MD_HISTORY_TOTAL = 80000
_MD_BLOCK = 100000


def _short_block(text: str, limit: int) -> str:
    if not text:
        return ""
    s = str(text)
    if len(s) <= limit:
        return s
    return s[: limit - 1] + "\n\n…（已截断，完整内容见同目录 `*_eval_*.jsonl` 对应行）\n"


def _conversation_turns(c: dict) -> list:
    msgs = c.get("messages")
    if isinstance(msgs, list) and msgs:
        return msgs
    h = c.get("history")
    if isinstance(h, list) and h:
        return h
    return []


def _format_history_md(msgs: list) -> str:
    if not msgs:
        return "_（无 `messages` / `history`）_\n"
    parts: list[str] = []
    total = 0
    for i, msg in enumerate(msgs):
        if not isinstance(msg, dict):
            continue
        role = msg.get("role", "?")
        content = msg.get("content", "")
        if not isinstance(content, str):
            content = json.dumps(content, ensure_ascii=False) if content is not None else ""
        body = _short_block(content, _MD_PER_MSG)
        block = f"**[{i}] {role}**\n\n```\n{body}\n```\n\n"
        if total + len(block) > _MD_HISTORY_TOTAL:
            parts.append(f"\n… 共 {len(msgs)} 条，后续因长度上限省略。\n")
            break
        parts.append(block)
        total += len(block)
    return "".join(parts)


def _format_driver_status_md(ds) -> str:
    if ds is None or ds == "":
        return "_（无 `driver_status`）_\n"
    try:
        s = json.dumps(ds, ensure_ascii=False, indent=2)
    except (TypeError, ValueError):
        s = str(ds)
    s = _short_block(s, _MD_BLOCK)
    return f"```json\n{s}\n```\n"


def _format_pref_md(pref) -> str:
    if pref is None or pref == "":
        return "_（无 `driver_preference`）_\n"
    s = pref if isinstance(pref, str) else json.dumps(pref, ensure_ascii=False, indent=2)
    return f"```\n{_short_block(s, _MD_BLOCK)}\n```\n"


def _write_shared_context_md(f, case: dict | None) -> None:
    if not case:
        f.write("_（无 case）_\n\n")
        return
    dq = case.get("driver_question") or case.get("user_input") or ""
    f.write("##### 司机输入\n\n")
    f.write(f"```\n{_short_block(str(dq), _MD_BLOCK)}\n```\n\n")
    f.write("##### 司机偏好 driver_preference\n\n")
    f.write(_format_pref_md(case.get("driver_preference")))
    f.write("\n")
    f.write("##### 司机状态 driver_status\n\n")
    f.write(_format_driver_status_md(case.get("driver_status")))
    evp = case.get("evaluation_points")
    if is_nonempty_str_or_collection(evp):
        f.write("##### Case evaluation_points\n\n")
        body = evp if isinstance(evp, str) else json.dumps(evp, ensure_ascii=False, indent=2)
        f.write(f"```\n{_short_block(body, _MD_BLOCK)}\n```\n\n")
    f.write("##### 历史对话（messages，否则 history）\n\n")
    f.write(_format_history_md(_conversation_turns(case)))


def _write_answer_critic_md(f, case: dict) -> None:
    f.write("##### 模型回复 answer\n\n")
    f.write(f"```\n{_short_block(case.get('answer') or '', _MD_BLOCK)}\n```\n\n")
    cr = _critic_row(case)
    f.write("##### Critic 评分与理由\n\n")
    if not cr:
        f.write("_（无 critic 字段）_\n\n")
        return
    fin = compute_final_score_10(cr)
    f.write(
        f"| score_format | score_tools | score_content | final_score_10 | format_pass | pass(final≥6) |\n"
        f"|---:|---:|---:|---:|:---:|:---:|\n"
        f"| {cr.get('score_format', '')} | {tools_score_10(cr)} | {content_score_10(cr)} | {fin:.2f} | "
        f"{'是' if format_pass(cr) else '否'} | {'是' if passed_by_final(cr) else '否'} |\n\n"
    )
    for rk in ("reason_format", "reason_tools", "reason_content"):
        if cr.get(rk):
            f.write(f"- **{rk}**: {cr.get(rk)}\n\n")
    if cr.get("critic_schema"):
        f.write(f"- **critic_schema**: `{cr.get('critic_schema')}`\n\n")


def _write_one_case_full_md(f, case: dict | None, *, heading_prefix: str = "") -> None:
    """单条 eval 行的完整可读块（历史、状态、偏好、输入、回复、critic）。"""
    if not case:
        f.write("_（未找到对应 eval 行）_\n\n")
        return
    tid = (case.get("trace_id") or "").strip() or "(空)"
    ui = _norm_user_input(case)
    ui_short = ui.replace("\n", " ").strip()
    if len(ui_short) > 80:
        ui_short = ui_short[:77] + "..."
    hp = heading_prefix or f"**trace_id** `{tid}` · **user_input** `{ui_short or '(空)'}`"
    f.write(f"{hp}\n\n")
    f.write(f"- **group_id**: `{case.get('group_id', '')}`\n")
    f.write(f"- **answer_model**: `{case.get('answer_model', '')}`\n")
    f.write(f"- **critic_model**: `{case.get('critic_model', '')}`\n\n")
    _write_shared_context_md(f, case)
    f.write("\n")
    _write_answer_critic_md(f, case)


def is_nonempty_str_or_collection(v) -> bool:
    if v is None:
        return False
    if isinstance(v, str):
        return bool(v.strip())
    if isinstance(v, (list, tuple, dict, set)):
        return len(v) > 0
    return True


def _case_at_index(cases: list, case_index: int | None) -> dict | None:
    if case_index is None:
        return None
    try:
        idx = int(case_index)
    except (TypeError, ValueError):
        return None
    if idx < 0 or idx >= len(cases):
        return None
    return cases[idx]


def _merge_context_base(c: dict) -> dict:
    """供 per_case_comparison 的共用上下文字段。"""
    turns = _conversation_turns(c)
    return {
        "driver_question": c.get("driver_question"),
        "user_input": c.get("user_input"),
        "driver_preference": c.get("driver_preference"),
        "driver_status": c.get("driver_status"),
        "evaluation_points": c.get("evaluation_points"),
        "history_messages": turns,
    }


def _write_per_case_full_md(f, case_indices: list[int], all_rows: dict[str, list]) -> None:
    """同一 case_index 在不同 label 下的回答与 critic 并排展示。"""
    f.write("## 逐条完整对照（按样本序号）\n\n")
    f.write(
        "以下每组 **共用** 司机偏好、状态、历史（取该序号在任一 eval 文件中的首条非空字段）；"
        "各 **Label** 下为对应实验组 + critic 的模型回复与打分。"
        "同一 `trace_id` 可能对应多轮不同提问，以 **case_index**（eval jsonl 行号，0-based）区分。\n\n"
    )
    for idx in case_indices:
        f.write(f"### 样本 #{idx}\n\n")
        ref_case = None
        for lab in all_rows:
            c = _case_at_index(all_rows.get(lab) or [], idx)
            if c:
                ref_case = c
                break
        if ref_case:
            tid = _norm_trace_id(ref_case)
            ui = _norm_user_input(ref_case).replace("\n", " ").strip()
            if len(ui) > 120:
                ui = ui[:117] + "..."
            f.write(f"- **trace_id**: `{tid}` · **user_input**: `{ui or '(空)'}`\n\n")
            f.write("#### 共用上下文\n\n")
            _write_shared_context_md(f, ref_case)
            f.write("\n---\n\n")
        for lab in sorted(all_rows.keys()):
            c = _case_at_index(all_rows.get(lab) or [], idx)
            f.write(f"#### Label `{lab}`\n\n")
            if not c:
                f.write("_（本 label 无该序号样本）_\n\n")
                continue
            f.write(
                f"- **group_id** `{c.get('group_id', '')}` · **answer_model** `{c.get('answer_model', '')}` · "
                f"**critic_model** `{c.get('critic_model', '')}`\n\n"
            )
            _write_answer_critic_md(f, c)
            f.write("\n")
        f.write("\n")


def _format_bucket_key(critic: dict) -> str:
    if not critic or not isinstance(critic, dict):
        return "missing"
    v = critic.get("score_format")
    try:
        i = int(v)
    except (TypeError, ValueError):
        return "other"
    if i in (0, 1, 2):
        return str(i)
    return "other"


def _critic_row(c: dict) -> dict:
    return c.get("critic") if isinstance(c.get("critic"), dict) else {}


def _empty_dimensions() -> dict:
    zhist = {str(i): 0 for i in range(11)}
    zcases = {str(i): [] for i in range(11)}
    return {
        "score_format": {"histogram": {}, "mean_raw": 0.0, "cases_by_score": {}},
        "score_tools": {"histogram": dict(zhist), "mean": 0.0, "cases_by_score": {k: list(v) for k, v in zcases.items()}},
        "score_content": {"histogram": dict(zhist), "mean": 0.0, "cases_by_score": {k: list(v) for k, v in zcases.items()}},
    }


def build_dimension_stats(cases: list) -> dict:
    """三维度：分布直方图 + 各分值对应 case 列表（trace_id / user_input 摘要）。"""
    if not cases:
        return _empty_dimensions()

    hist_f: Counter[str] = Counter()
    hist_t: Counter[str] = Counter()
    hist_c: Counter[str] = Counter()
    cases_f: dict[str, list] = {}
    cases_t: dict[str, list] = {str(i): [] for i in range(11)}
    cases_c: dict[str, list] = {str(i): [] for i in range(11)}
    sum_f_raw = 0
    n = len(cases)

    for i, c in enumerate(cases):
        ref = _case_ref(c, case_index=i)
        cr = _critic_row(c)
        fk = _format_bucket_key(cr)
        hist_f[fk] += 1
        cases_f.setdefault(fk, []).append(ref)
        try:
            sum_f_raw += int(cr.get("score_format")) if cr.get("score_format") is not None else 0
        except (TypeError, ValueError):
            pass

        tv = tools_score_10(cr)
        cv = content_score_10(cr)
        tk, ck = str(tv), str(cv)
        hist_t[tk] += 1
        hist_c[ck] += 1
        cases_t[tk].append(ref)
        cases_c[ck].append(ref)

    hist_tools = {str(i): int(hist_t.get(str(i), 0)) for i in range(11)}
    hist_content = {str(i): int(hist_c.get(str(i), 0)) for i in range(11)}

    tools_vals = [tools_score_10(_critic_row(c)) for c in cases]
    content_vals = [content_score_10(_critic_row(c)) for c in cases]

    return {
        "score_format": {
            "histogram": {k: int(v) for k, v in sorted(hist_f.items(), key=lambda kv: kv[0])},
            "mean_raw": round(sum_f_raw / n, 4) if n else 0.0,
            "cases_by_score": {k: list(v) for k, v in sorted(cases_f.items(), key=lambda kv: kv[0])},
        },
        "score_tools": {
            "histogram": hist_tools,
            "mean": round(sum(tools_vals) / n, 3) if n else 0.0,
            "cases_by_score": cases_t,
        },
        "score_content": {
            "histogram": hist_content,
            "mean": round(sum(content_vals) / n, 3) if n else 0.0,
            "cases_by_score": cases_c,
        },
    }


def load_evals(eval_dir: Path, group_ids: list, critic_models: list) -> dict:
    out = {}
    for gid in group_ids:
        for cm in critic_models:
            label = f"{gid}__{cm}"
            path = eval_dir / f"{gid}_eval_{cm}.jsonl"
            rows = []
            if path.is_file():
                with open(path, encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if line:
                            rows.append(json.loads(line))
            else:
                print(f"[WARN] missing {path}")
            out[label] = rows
    return out


def summarize(label: str, cases: list) -> dict:
    if not cases:
        return {
            "label": label,
            "total_cases": 0,
            "legacy_rate": 0.0,
            "format_pass_rate": 0.0,
            "mean_score_format_raw": 0.0,
            "mean_score_tools": 0.0,
            "mean_score_content": 0.0,
            "mean_final_score_10": 0.0,
            "pass_rate_final_ge_6": 0.0,
            "histogram_final_floor": {str(i): 0 for i in range(11)},
            "dimensions": _empty_dimensions(),
        }
    n = len(cases)
    legacy_n = sum(1 for c in cases if is_legacy_critic_block(_critic_row(c)))
    fmt_ok = sum(1 for c in cases if format_pass(_critic_row(c)))
    tools_vals = [tools_score_10(_critic_row(c)) for c in cases]
    content_vals = [content_score_10(_critic_row(c)) for c in cases]
    fmt_raw_vals: list[int] = []
    for c in cases:
        cr = _critic_row(c)
        try:
            if cr.get("score_format") is not None:
                fmt_raw_vals.append(int(cr.get("score_format")))
            else:
                fmt_raw_vals.append(0)
        except (TypeError, ValueError):
            fmt_raw_vals.append(0)
    mean_fmt_raw = round(sum(fmt_raw_vals) / n, 4) if n else 0.0

    finals = [compute_final_score_10(_critic_row(c)) for c in cases]
    pass_n = sum(1 for c in cases if passed_by_final(_critic_row(c)))

    hist: Counter[int] = Counter()
    for v in finals:
        hist[int(math.floor(min(10, max(0.0, float(v)))))] += 1

    dimensions = build_dimension_stats(cases)

    return {
        "label": label,
        "total_cases": n,
        "legacy_rate": round(legacy_n / n, 4),
        "format_pass_rate": round(fmt_ok / n, 4),
        "mean_score_format_raw": mean_fmt_raw,
        "mean_score_tools": round(sum(tools_vals) / n, 3),
        "mean_score_content": round(sum(content_vals) / n, 3),
        "mean_final_score_10": round(sum(finals) / n, 3),
        "pass_rate_final_ge_6": round(pass_n / n, 4),
        "histogram_final_floor": {str(i): int(hist.get(i, 0)) for i in range(11)},
        "dimensions": dimensions,
    }


def _case_final_score(case: dict | None) -> float:
    if not case:
        return 0.0
    return compute_final_score_10(_critic_row(case))


def _filter_refs_by_final_lt(refs: list, cases: list, *, max_final: float) -> list:
    """仅保留 final_score_10 < max_final 的样本引用。"""
    out: list = []
    for r in refs:
        case = _case_at_index(cases, r.get("case_index"))
        if case is not None and _case_final_score(case) < max_final:
            out.append(r)
    return out


def _filter_case_indices_by_final_lt(
    all_rows: dict[str, list],
    labels: list[str],
    *,
    max_final: float,
) -> list[int]:
    """任一 label 在该序号上 final_score_10 < max_final 则保留。"""
    indices = _all_case_indices_ordered(all_rows, labels)
    kept: list[int] = []
    for idx in indices:
        for lab in labels:
            case = _case_at_index(all_rows.get(lab) or [], idx)
            if case is not None and _case_final_score(case) < max_final:
                kept.append(idx)
                break
    return kept


def _write_case_details_for_refs_md(f, refs: list, cases: list) -> None:
    """按 case_index 从 eval 行还原完整 Markdown（refs 含 case_index / trace_id / user_input 摘要）。"""
    for i, r in enumerate(refs, 1):
        idx = r.get("case_index")
        case = _case_at_index(cases, idx)
        tid = (r.get("trace_id") or "").strip()
        ui = (r.get("user_input") or "").strip()
        f.write(f"###### 样例 {i}（case_index={idx}）\n\n")
        _write_one_case_full_md(
            f,
            case,
            heading_prefix=f"**trace_id** `{tid or '(空)'}` · **user_input** `{ui or '(空)'}`",
        )


def write_md(
    summaries: dict,
    out: Path,
    all_rows: dict[str, list],
    *,
    reference_heading: str | None = None,
    md_detail_max_final: float | None = None,
):
    labels = list(summaries.keys())
    with open(out, "w", encoding="utf-8") as f:
        f.write("# 评估汇总\n\n")
        if md_detail_max_final is not None:
            f.write(
                f"> 逐条详情仅展示 **final_score_10 < {md_detail_max_final:g}** 的样本；"
                "上方汇总表与分布统计仍基于全量评测。\n\n"
            )
        f.write(
            "| Label | Cases | Legacy% | Format✓ | mean_fmt(raw) | mean_tools | mean_content | mean_final | pass(final≥6) |\n"
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|\n"
        )
        for lid in labels:
            s = summaries[lid]
            f.write(
                f"| {lid} | {s['total_cases']} | {s['legacy_rate']*100:.1f}% | "
                f"{s['format_pass_rate']*100:.1f}% | {s.get('mean_score_format_raw', 0):.2f} | "
                f"{s['mean_score_tools']:.2f} | "
                f"{s['mean_score_content']:.2f} | {s['mean_final_score_10']:.2f} | "
                f"{s['pass_rate_final_ge_6']*100:.1f}% |\n"
            )
        if len(labels) >= 2:
            base = labels[0]
            heading = reference_heading or "baseline（首列）"
            f.write(f"\n## vs {heading}\n\n")
            f.write("| vs | ΔFormat✓ | Δmean_tools | Δmean_content | Δmean_final | Δpass |\n|---|---:|---:|---:|---:|---:|\n")
            b = summaries[base]
            for lid in labels[1:]:
                o = summaries[lid]
                f.write(
                    f"| {lid} | {(o['format_pass_rate']-b['format_pass_rate'])*100:+.1f}% | "
                    f"{o['mean_score_tools']-b['mean_score_tools']:+.2f} | "
                    f"{o['mean_score_content']-b['mean_score_content']:+.2f} | "
                    f"{o['mean_final_score_10']-b['mean_final_score_10']:+.2f} | "
                    f"{(o['pass_rate_final_ge_6']-b['pass_rate_final_ge_6'])*100:+.1f}% |\n"
                )

        f.write("\n## final_score_10 分布（向下取整到 0～10 档）\n\n")
        for lid in labels:
            s = summaries[lid]
            h = s.get("histogram_final_floor") or {}
            f.write(f"### {lid}\n\n")
            f.write("| floor | count | pct |\n|---:|---:|---:|\n")
            tot = max(1, s["total_cases"])
            for i in range(11):
                c = int(h.get(str(i), 0))
                f.write(f"| {i} | {c} | {100.0*c/tot:.1f}% |\n")
            f.write("\n")

        f.write("## 三维度：分布与分档对应 case（每条含完整上下文）\n\n")
        f.write(
            "以下 **score_format** 按 critic 原始整数字段分档（`0`/`1`/`2`/`missing`/`other`）；"
            "**score_tools** / **score_content** 为 0～10 整数分档（legacy 时与 `critic_result` 映射一致）。\n"
            "各分档下列出 **完整** 历史、司机状态、偏好、输入、模型回复与 critic 理由（极大行可能在文末注明截断，原始见 `*_eval_*.jsonl`）。\n"
            "`comparison_summary.json` 的 `dimensions.*.cases_by_score` 含 `case_index` + trace_id 摘要，便于机器处理。\n\n"
        )
        for lid in labels:
            s = summaries[lid]
            dims = s.get("dimensions") or {}
            cases_for_label = all_rows.get(lid) or []
            f.write(f"### {lid}\n\n")
            for dim_key, dim_title in (
                ("score_format", "score_format"),
                ("score_tools", "score_tools（0～10）"),
                ("score_content", "score_content（0～10）"),
            ):
                block = dims.get(dim_key) or {}
                hist = block.get("histogram") or {}
                mean_v = block.get("mean_raw") if dim_key == "score_format" else block.get("mean")
                f.write(f"#### {dim_title}\n\n")
                if mean_v is not None:
                    f.write(f"- 均值（本维度）: **{mean_v}**\n\n")
                tot = max(1, s["total_cases"])
                cases_by = block.get("cases_by_score") or {}
                if dim_key == "score_format":
                    keys = sorted(cases_by.keys(), key=lambda x: (len(str(x)), str(x)))
                else:
                    keys = [str(i) for i in range(11)]
                f.write("| 分值 | 条数 | 占比 |\n|---:|---:|---:|\n")
                for k in keys:
                    cnt = int(hist.get(k, 0)) if isinstance(hist, dict) else 0
                    if dim_key != "score_format" and cnt == 0:
                        continue
                    pct = 100.0 * cnt / tot
                    f.write(f"| {k} | {cnt} | {pct:.1f}% |\n")
                f.write("\n")
                for k in keys:
                    cnt = int(hist.get(k, 0)) if isinstance(hist, dict) else 0
                    refs = cases_by.get(k) or []
                    if dim_key != "score_format" and cnt == 0 and not refs:
                        continue
                    if dim_key == "score_format" and cnt == 0 and not refs:
                        continue
                    pct = 100.0 * cnt / tot
                    f.write(f"##### 分值 `{k}` — {cnt} 条（{pct:.1f}%）\n\n")
                    detail_refs = refs
                    if md_detail_max_final is not None:
                        detail_refs = _filter_refs_by_final_lt(
                            refs, cases_for_label, max_final=md_detail_max_final,
                        )
                    if detail_refs:
                        _write_case_details_for_refs_md(f, detail_refs, cases_for_label)
                        f.write("\n")
                    elif refs and md_detail_max_final is not None:
                        f.write(
                            f"_（本档共 {len(refs)} 条，均无 final_score_10 < {md_detail_max_final:g}，"
                            "已按过滤规则省略详情）_\n\n"
                        )
                    else:
                        f.write("_（无样本）_\n\n")
                f.write("\n")

        if md_detail_max_final is not None:
            case_indices = _filter_case_indices_by_final_lt(
                all_rows, labels, max_final=md_detail_max_final,
            )
        else:
            case_indices = _all_case_indices_ordered(all_rows, labels)
        if case_indices:
            _write_per_case_full_md(f, case_indices, all_rows)

        f.write(
            "## 说明\n\n"
            "- **新口径**（`critic_schema=v2_tools`）：`score_format∈{0,1}`（历史跑次中偶见已弃用的 `2`，仍视为格式通过），`score_tools`/`score_content` 为 0～10；"
            "`final_score_10 = (0.6*tools+0.4*content) * (0.2 if format 未通过 else 1)`。\n"
            "- **旧口径**（无 `score_tools`）：视为 legacy，`format_pass` 等价于原 `score_format==1`；"
            "tools/content 由 0/1 映射后再算 `final_score_10`。\n"
            "- 每条样本的 `critic` 内应始终含 `score_format`、`score_tools`、`score_content` 及对应 `reason_*`（Step2 已归一化写入 `*_eval_*.jsonl`）。\n"
            "- 机器可读全量：`per_case_comparison.jsonl`（含 `context` 与各 label 的 `answer`）；原始行仍以各 `*_eval_*.jsonl` 为准。\n"
        )


def _all_case_indices_ordered(all_rows: dict[str, list], labels: list[str]) -> list[int]:
    """按首列 label 的 eval 行序（0-based），保留同 trace_id 的多条样本。"""
    if not labels:
        return []
    base = all_rows.get(labels[0]) or []
    return list(range(len(base)))


def main():
    p = argparse.ArgumentParser(description="评估报告汇总")
    p.add_argument("--eval-dir", type=str, required=True)
    p.add_argument("--output-dir", type=str, required=True)
    p.add_argument("--group-ids", nargs="+", required=True)
    p.add_argument("--critic-models", nargs="+", default=["deepseek"])
    args = p.parse_args()

    eval_dir = Path(args.eval_dir)
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    all_rows = load_evals(eval_dir, args.group_ids, args.critic_models)
    summaries = {k: summarize(k, v) for k, v in all_rows.items()}

    with open(out_dir / "comparison_summary.json", "w", encoding="utf-8") as f:
        json.dump({"groups": summaries}, f, ensure_ascii=False, indent=2)

    write_md(summaries, out_dir / "comparison_summary.md", all_rows)

    per_case_rows: list[dict] = []
    base_label = next(iter(all_rows.keys()), None)
    base_cases = all_rows.get(base_label) or [] if base_label else []
    for i, base in enumerate(base_cases):
        tid = _norm_trace_id(base)
        row: dict = {
            "case_index": i,
            "trace_id": tid,
            "user_input": base.get("user_input") or "",
            "driver_question": base.get("driver_question"),
            "context": _merge_context_base(base),
            "scores": {},
        }
        for label, cases in all_rows.items():
            if i >= len(cases):
                continue
            c = cases[i]
            if _norm_trace_id(c) != tid or _norm_user_input(c) != _norm_user_input(base):
                print(
                    f"[WARN] case_index={i} mismatch between {base_label!r} and {label!r}: "
                    f"trace_id/user_input differ, still keyed by index"
                )
            cr = _critic_row(c)
            row["scores"][label] = {
                "group_id": c.get("group_id"),
                "answer_model": c.get("answer_model"),
                "critic_model": c.get("critic_model"),
                "answer": c.get("answer") or "",
                "legacy": is_legacy_critic_block(cr),
                "critic_schema": cr.get("critic_schema"),
                "score_format": cr.get("score_format"),
                "score_tools": cr.get("score_tools", tools_score_10(cr)),
                "score_content": cr.get("score_content", content_score_10(cr)),
                "reason_format": cr.get("reason_format", ""),
                "reason_tools": cr.get("reason_tools", ""),
                "reason_content": cr.get("reason_content", ""),
                "final_score_10": compute_final_score_10(cr),
                "format_pass": format_pass(cr),
                "pass_final_ge_6": passed_by_final(cr),
            }
        per_case_rows.append(row)
    with open(out_dir / "per_case_comparison.jsonl", "w", encoding="utf-8") as f:
        for row in per_case_rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    print("Step3 done →", out_dir / "comparison_summary.md")


if __name__ == "__main__":
    main()
