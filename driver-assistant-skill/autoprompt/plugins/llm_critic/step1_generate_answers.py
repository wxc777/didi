# -*- coding: utf-8 -*-
"""Step1: 按实验组调用 LLM 生成回答（JSONL：history + 用户偏好 + user_input + driver_status）。"""

import argparse
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Optional, Tuple

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
_MODULE_DIR = Path(__file__).resolve().parent
_DEFAULT_DATA_SOURCE = _REPO_ROOT / "examples" / "data.jsonl"

_DROP_PASSTHROUGH_KEYS = frozenset({"query", "actual_query"})

from autoprompt.llm import LLMRequest
from plugins.llm_critic.eval_config import DEFAULT_GROUP_ID
from plugins.llm_critic.llm_settings import (
    GENERATION_MAX_TOKENS,
    GENERATION_TEMPERATURE,
    LLM_OPTIONS,
    SAVE_STEP,
    resolve_llm,
)


def is_nonempty(value) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, tuple, set)):
        return len(value) > 0
    if isinstance(value, dict):
        return len(value) > 0
    return True


def _driver_status_to_text(driver_status: object) -> str:
    if driver_status is None:
        return ""
    if isinstance(driver_status, str):
        return driver_status.strip()
    return json.dumps(driver_status, ensure_ascii=False, indent=2)


def _preference_to_text(driver_preference: object) -> str:
    if driver_preference is None:
        return ""
    if isinstance(driver_preference, str):
        return driver_preference.strip()
    return json.dumps(driver_preference, ensure_ascii=False, indent=2)


def jsonl_row_to_case(row: dict, *, source_stem: str, line_no: int) -> dict:
    history = row.get("history") or []
    if not isinstance(history, list):
        raise ValueError(f"line {line_no}: history must be a list")
    user_input = row.get("user_input", "")
    if user_input is None:
        user_input = ""
    user_input = str(user_input).strip()

    preference_body = _preference_to_text(row.get("driver_preference"))
    status_body = _driver_status_to_text(row.get("driver_status"))
    last_user_content = rebuild_last_user_message(
        preference_body, user_input, status_body, "preference_first"
    )

    messages = [{"role": "system", "content": ""}]
    for i, turn in enumerate(history):
        if not isinstance(turn, dict):
            raise ValueError(f"line {line_no}: history[{i}] must be an object")
        role = turn.get("role")
        if role not in ("user", "assistant", "system"):
            raise ValueError(f"line {line_no}: invalid role {role!r}")
        messages.append({"role": role, "content": str(turn.get("content", ""))})
    messages.append({"role": "user", "content": last_user_content})

    case: dict = {k: v for k, v in row.items() if k not in _DROP_PASSTHROUGH_KEYS and is_nonempty(v)}
    case["input"] = messages

    tid = row.get("trace_id")
    if isinstance(tid, str) and tid.strip():
        case["trace_id"] = tid.strip()
    else:
        case["trace_id"] = f"{source_stem}_{line_no:06d}"

    return case


def load_source_data(data_source_path: str) -> list:
    path = Path(data_source_path)
    if not path.is_file():
        raise FileNotFoundError(f"Data source not found: {path}")

    if path.suffix.lower() == ".jsonl":
        cases = []
        stem = path.stem
        with open(path, "r", encoding="utf-8") as f:
            for line_no, line in enumerate(f, start=1):
                line = line.strip()
                if not line:
                    continue
                row = json.loads(line)
                if not isinstance(row, dict):
                    raise ValueError(f"{path}:{line_no}: each line must be a JSON object")
                cases.append(jsonl_row_to_case(row, source_stem=stem, line_no=line_no))
        return cases

    with open(path, "r", encoding="utf-8") as f:
        content = f.read()
    content = re.sub(r"\}\s*\n\s*\{", "},\n{", content)
    data = json.loads(content)
    if not isinstance(data, list):
        raise ValueError(f"{path}: legacy JSON must be a top-level array")
    return data


def parse_last_user_message(content: str) -> Tuple[str, str, str]:
    """解析最后一条 user：用户偏好、用户问题、司机状态（兼容旧版两节格式）。"""
    pattern_pref_first = (
        r"## 用户偏好\n(.*?)\n\n## 用户问题\n(.*?)\n\n## 司机状态\n(.*)"
    )
    match = re.search(pattern_pref_first, content, re.DOTALL)
    if match:
        return (
            match.group(1).strip(),
            match.group(2).strip(),
            match.group(3).strip(),
        )

    pattern_status_first = r"## 司机状态\n(.*?)\n\n## 司机输入问题\n(.*)"
    match = re.search(pattern_status_first, content, re.DOTALL)
    if match:
        status_body, question_body = match.group(1).strip(), match.group(2).strip()
        return "", question_body, status_body

    pattern_question_first = r"## 司机输入问题\n(.*?)\n\n## 司机状态\n(.*)"
    match = re.search(pattern_question_first, content, re.DOTALL)
    if match:
        question_body, status_body = match.group(1).strip(), match.group(2).strip()
        return "", question_body, status_body

    raise ValueError(f"Cannot parse last user message: {content[:200]}")


def rebuild_last_user_message(
    preference_body: str,
    question_body: str,
    status_body: str,
    concat_order: str,
) -> str:
    if concat_order == "preference_first":
        return (
            f"## 用户偏好\n{preference_body}\n\n"
            f"## 用户问题\n{question_body}\n\n"
            f"## 司机状态\n{status_body}"
        )
    if concat_order == "status_first":
        return f"## 司机状态\n{status_body}\n\n## 司机输入问题\n{question_body}"
    if concat_order == "question_first":
        return f"## 司机输入问题\n{question_body}\n\n## 司机状态\n{status_body}"
    raise ValueError(f"Unknown concat_order: {concat_order}")


def history_messages_for_answers_file(full_messages: list) -> list:
    if len(full_messages) < 2:
        return []
    return [m.copy() for m in full_messages[1:-1]]


def prepare_messages_for_group(source_data: list, group_config: dict) -> list:
    replacement_prompt = None
    if group_config.get("system_prompt"):
        replacement_prompt = str(group_config["system_prompt"])
    elif group_config.get("system_prompt_path"):
        raw = group_config["system_prompt_path"]
        prompt_path = Path(raw) if Path(raw).is_absolute() else _MODULE_DIR / raw
        with open(prompt_path, "r", encoding="utf-8") as f:
            replacement_prompt = f.read()

    concat_order = group_config.get("concat_order", "preference_first")
    group_id = group_config["group_id"]
    prepared = []

    for case in source_data:
        messages = [msg.copy() for msg in case["input"]]
        preference_body = ""
        question_body = ""
        status_body = ""

        if replacement_prompt is not None:
            messages[0] = {"role": "system", "content": replacement_prompt}

        last_msg = messages[-1]
        if last_msg["role"] == "user":
            try:
                preference_body, question_body, status_body = parse_last_user_message(
                    last_msg["content"]
                )
                messages[-1] = {
                    "role": "user",
                    "content": rebuild_last_user_message(
                        preference_body, question_body, status_body, concat_order
                    ),
                }
            except ValueError as e:
                print(f"[WARN] parse last user trace_id={case.get('trace_id', '?')}: {e}")

        prepared_row: dict = {"group_id": group_id, "messages": messages, "driver_question": question_body}
        am = group_config.get("answer_model")
        if isinstance(am, str) and am.strip():
            prepared_row["answer_model"] = am.strip()
        for k, v in case.items():
            if k in ("input", "messages") or k in _DROP_PASSTHROUGH_KEYS:
                continue
            if is_nonempty(v):
                prepared_row[k] = v
        prepared.append(prepared_row)

    return prepared


def count_existing_lines(filepath: Path) -> int:
    if not filepath.exists():
        return 0
    count = 0
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    json.loads(line)
                    count += 1
                except json.JSONDecodeError:
                    pass
    return count


def call_llm_for_case(case: dict, llm_request: LLMRequest) -> dict:
    answer, thinking, finish_reason = llm_request.get_llm_resp(
        messages=case["messages"],
        temperature=GENERATION_TEMPERATURE,
        max_tokens=GENERATION_MAX_TOKENS,
        stream=False,
    )
    out: dict = {}
    for k, v in case.items():
        if k in ("input", "messages", "group_id") or k in _DROP_PASSTHROUGH_KEYS:
            continue
        if is_nonempty(v):
            out[k] = v
    out["group_id"] = case["group_id"]
    out["messages"] = history_messages_for_answers_file(case["messages"])
    out["answer"] = answer if answer is not None else ""
    th = thinking if thinking is not None else ""
    fr = finish_reason if finish_reason is not None else ""
    if is_nonempty(th):
        out["thinking"] = th
    if is_nonempty(fr):
        out["finish_reason"] = fr
    if is_nonempty(case.get("driver_question")):
        out["driver_question"] = case["driver_question"]
    return out


def generate_answers_for_group(
    group_config: dict,
    source_data: list,
    llm_request: LLMRequest,
    output_dir: Path,
    workers: int,
    resumable: bool,
    max_cases: int,
):
    group_id = group_config["group_id"]
    output_file = output_dir / f"{group_id}_answers.jsonl"

    print(f"\n{'='*60}\nGroup: {group_id}\nOutput: {output_file}\n{'='*60}")

    prepared = prepare_messages_for_group(source_data, group_config)
    if max_cases > 0:
        prepared = prepared[:max_cases]

    skip = count_existing_lines(output_file) if resumable else 0
    if skip > 0:
        print(f"Resume: skip {skip}")
    remaining = prepared[skip:]
    if not remaining:
        print(f"Nothing to do for {group_id}")
        return

    mode = "a" if resumable else "w"
    completed = 0

    with open(output_file, mode, encoding="utf-8") as f:
        if workers > 1:
            with ThreadPoolExecutor(max_workers=workers) as executor:
                futures = {
                    executor.submit(call_llm_for_case, case, llm_request): i
                    for i, case in enumerate(remaining)
                }
                for future in as_completed(futures):
                    result = future.result()
                    f.write(json.dumps(result, ensure_ascii=False) + "\n")
                    completed += 1
                    if completed % SAVE_STEP == 0:
                        f.flush()
                        print(f"  [{group_id}] {completed}/{len(remaining)}")
        else:
            for case in remaining:
                result = call_llm_for_case(case, llm_request)
                f.write(json.dumps(result, ensure_ascii=False) + "\n")
                completed += 1
                if completed % SAVE_STEP == 0:
                    f.flush()
                    print(f"  [{group_id}] {completed}/{len(remaining)}")

    print(f"Group {group_id}: {completed} done")


def resolve_data_source_path(cli_path: Optional[str] = None) -> str:
    from autoprompt.config import load_config, resolve_data_source_path as _resolve

    return _resolve(load_config(), cli_path)


_DEFAULT_CONCAT_ORDER = "preference_first"


def default_group_config(
    *,
    group_id: Optional[str] = None,
    system_prompt_path: Optional[str] = None,
    system_prompt_text: Optional[str] = None,
    generation_model: Optional[str] = None,
) -> dict:
    cfg: dict = {
        "group_id": group_id or DEFAULT_GROUP_ID,
        "concat_order": _DEFAULT_CONCAT_ORDER,
    }
    if system_prompt_text:
        cfg["system_prompt"] = system_prompt_text
    elif system_prompt_path:
        cfg["system_prompt_path"] = system_prompt_path
    if generation_model:
        cfg["answer_model"] = generation_model
    return cfg


def main():
    parser = argparse.ArgumentParser(description="autoprompt eval Step1: generate answers")
    parser.add_argument("--data-source", type=str, default=None)
    parser.add_argument("--output-dir", type=str, required=True)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--resumable", "-r", action="store_true")
    parser.add_argument("--max-cases", type=int, default=0)
    parser.add_argument("--group-id", type=str, default=None)
    parser.add_argument("--system-prompt", type=str, default=None, help="system prompt 文件路径")
    parser.add_argument("--generation-model", type=str, default=None, choices=list(LLM_OPTIONS.keys()))
    parser.add_argument("--answer-model", type=str, default=None, choices=list(LLM_OPTIONS.keys()), help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.answer_model and not args.generation_model:
        args.generation_model = args.answer_model

    data_path = resolve_data_source_path(args.data_source)
    source_data = load_source_data(data_path)
    print(f"Loaded {len(source_data)} cases from {data_path}")

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    group = default_group_config(
        group_id=args.group_id,
        system_prompt_path=args.system_prompt,
        generation_model=args.generation_model,
    )
    generate_answers_for_group(
        group_config=group,
        source_data=source_data,
        llm_request=resolve_llm(args.generation_model),
        output_dir=out_dir,
        workers=args.workers,
        resumable=args.resumable,
        max_cases=args.max_cases,
    )
    print("Step1 done.")


if __name__ == "__main__":
    main()
