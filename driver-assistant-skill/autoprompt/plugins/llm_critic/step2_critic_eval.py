# -*- coding: utf-8 -*-
"""Step2: LLM critic 对 Step1 回答打分（critic_system + rule_context，三维 0/1 + 0~10 + 0~10）。"""

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import List, Optional

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent

from autoprompt.llm import LLMRequest
from plugins.llm_critic.eval_config import DEFAULT_GROUP_ID
from plugins.llm_critic.llm_settings import (
    EVAL_MAX_TOKENS,
    EVAL_SYSTEM_PROMPT_PATH,
    EVAL_TEMPERATURE,
    LLM_OPTIONS,
    RULE_CONTEXT_PROMPT_PATH,
    SAVE_STEP,
)
from autoprompt.critic import enrich_critic_for_storage, ensure_critic_shape, parse_critic_llm_json

CRITIC_EVAL_MAX_RETRIES = 3


def _critic_parse_empty(parsed: dict) -> bool:
    return not any(str(parsed.get(k) or "").strip() for k in ("reason_format", "reason_tools", "reason_content"))


def _critic_block_failed(block: dict) -> bool:
    if not str(block.get("raw_response") or "").strip():
        return True
    return block.get("final_score_10") == 0.0 and _critic_parse_empty(block)


def _parse_critic_response(answer: str, thinking: str) -> dict:
    parsed = parse_critic_llm_json(answer or "")
    if _critic_parse_empty(parsed) and thinking:
        from_thinking = parse_critic_llm_json(thinking)
        if not _critic_parse_empty(from_thinking):
            parsed = from_thinking
    return parsed

_DROP_PASSTHROUGH_KEYS = frozenset({"query", "actual_query"})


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


def history_messages_from_case(case_messages: list) -> list:
    if not case_messages:
        return []
    if (
        len(case_messages) >= 2
        and case_messages[0].get("role") == "system"
        and case_messages[-1].get("role") == "user"
    ):
        return [m.copy() for m in case_messages[1:-1]]
    return [m.copy() for m in case_messages]


def count_existing_lines(filepath: Path) -> int:
    if not filepath.exists():
        return 0
    n = 0
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    json.loads(line)
                    n += 1
                except json.JSONDecodeError:
                    pass
    return n


def _driver_status_text(driver_status) -> str:
    if driver_status is None:
        return ""
    if isinstance(driver_status, dict):
        return json.dumps(driver_status, ensure_ascii=False, indent=2)
    return str(driver_status)


def _build_critic_system_message(critic_body: str, rule_context: str) -> str:
    return (
        f"{critic_body.rstrip()}\n\n"
        "【Rule Context（业务法典，与上节 Critic System 一并作为判分依据）】\n"
        f"{rule_context.rstrip()}"
    )


class OrderCriticAgent:
    def __init__(self, llm_request: LLMRequest, critic_system_prompt: str, rule_context: str):
        self.llm_request = llm_request
        self.system_message = _build_critic_system_message(critic_system_prompt, rule_context)
        self.temperature = EVAL_TEMPERATURE
        self.max_tokens = EVAL_MAX_TOKENS

    def evaluate(
        self,
        *,
        driver_status: str,
        driver_question: str,
        assistant_answer: str,
        history_messages: Optional[List] = None,
        evaluation_points: str = "",
        driver_preference: str = "",
    ) -> dict:
        history_text = "无历史对话"
        if history_messages:
            parts = []
            for msg in history_messages:
                label = "用户" if msg["role"] == "user" else "助理"
                parts.append(f"{label}：{msg['content']}")
            history_text = "\n".join(parts)

        pref = (driver_preference or "").strip() or "无"
        evp = (evaluation_points or "").strip() or "无特殊评估点，请仅依据 Rule Context 与 Critic System 判定。"

        user_msg = (
            f"## 历史对话\n{history_text}\n\n"
            f"## 司机状态（JSON 文本）\n{driver_status or '无'}\n\n"
            f"## 司机偏好（仅内部参考，禁止要求模型复述；用于校验是否违规泄露）\n{pref}\n\n"
            f"## 司机当前问题\n{driver_question or '无'}\n\n"
            f"## Case Evaluation Points（本 case 额外评估点，可与通用规则叠加）\n{evp}\n\n"
            f"## 待评估回复（助理本轮完整输出）\n{assistant_answer or '无'}\n\n"
            "请严格只输出一个 JSON 对象（不要代码块围栏），字段必须齐全且类型正确：\n"
            "score_format（整数，仅允许 0 或 1）、score_tools（0~10 整数）、score_content（0~10 整数）、"
            "reason_format、reason_tools、reason_content（均为字符串）。"
        )
        messages = [
            {"role": "system", "content": self.system_message},
            {"role": "user", "content": user_msg},
        ]
        extra_body = {"chat_template_kwargs": {"thinking": True}}
        block: dict = {}
        for attempt in range(CRITIC_EVAL_MAX_RETRIES):
            answer, thinking, _ = self.llm_request.get_llm_resp(
                messages=messages,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                stream=True,
                extra_body=extra_body,
            )
            if answer is None and thinking is None:
                if attempt < CRITIC_EVAL_MAX_RETRIES - 1:
                    print(
                        f"[WARN] critic LLM 调用失败，重试 {attempt + 2}/{CRITIC_EVAL_MAX_RETRIES}",
                        file=sys.stderr,
                    )
                    continue
                answer, thinking = "", ""

            parsed = _parse_critic_response(answer or "", thinking or "")
            block = ensure_critic_shape(enrich_critic_for_storage(parsed))
            block["raw_response"] = answer or ""
            block["thinking"] = thinking or ""
            if not _critic_block_failed(block):
                return block
            if attempt < CRITIC_EVAL_MAX_RETRIES - 1:
                print(
                    f"[WARN] critic 评分解析为空，重试 {attempt + 2}/{CRITIC_EVAL_MAX_RETRIES}",
                    file=sys.stderr,
                )
        return block


def evaluate_group(
    group_id: str,
    critic_model: str,
    answers_path: Path,
    critic: OrderCriticAgent,
    output_dir: Path,
    workers: int,
    resumable: bool,
    max_cases: int,
):
    output_file = output_dir / f"{group_id}_eval_{critic_model}.jsonl"
    print(f"\n=== {group_id} → {output_file}")

    cases = []
    with open(answers_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                cases.append(json.loads(line))
    if max_cases > 0:
        cases = cases[:max_cases]
    if not cases:
        print(f"No cases in {answers_path}")
        return

    skip = count_existing_lines(output_file) if resumable else 0
    remaining = cases[skip:]
    if not remaining:
        print("All evaluated (resume).")
        return

    mode = "a" if resumable else "w"
    done = 0

    def one(case: dict) -> dict:
        hist = history_messages_from_case(case.get("messages") or [])
        dq = case.get("driver_question") or case.get("user_input") or ""
        dq = str(dq)
        dp = case.get("driver_preference")
        if dp is not None and not isinstance(dp, str):
            dp = str(dp)
        evp = case.get("evaluation_points")
        if evp is not None and not isinstance(evp, str):
            evp = json.dumps(evp, ensure_ascii=False)
        fb = critic.evaluate(
            driver_status=_driver_status_text(case.get("driver_status")),
            driver_question=dq,
            assistant_answer=case.get("answer", "") or "",
            history_messages=hist,
            evaluation_points=str(evp or ""),
            driver_preference=str(dp or ""),
        )
        out = {k: v for k, v in case.items() if k not in _DROP_PASSTHROUGH_KEYS and is_nonempty(v)}
        out["group_id"] = group_id
        out["critic_model"] = critic_model
        out["messages"] = hist
        out["answer"] = case.get("answer", "") or ""
        critic_out = {k: v for k, v in fb.items() if k not in ("raw_response", "thinking")}
        out["critic"] = critic_out
        if is_nonempty(fb.get("raw_response")):
            out["critic_raw_response"] = fb["raw_response"]
        if is_nonempty(fb.get("thinking")):
            out["critic_thinking"] = fb["thinking"]
        return out

    with open(output_file, mode, encoding="utf-8") as f:
        if workers > 1:
            with ThreadPoolExecutor(max_workers=workers) as ex:
                futs = [ex.submit(one, c) for c in remaining]
                for fut in as_completed(futs):
                    f.write(json.dumps(fut.result(), ensure_ascii=False) + "\n")
                    done += 1
                    if done % SAVE_STEP == 0:
                        f.flush()
                        print(f"  {done}/{len(remaining)}")
        else:
            for c in remaining:
                f.write(json.dumps(one(c), ensure_ascii=False) + "\n")
                done += 1
                if done % SAVE_STEP == 0:
                    f.flush()
    print(f"Evaluated {done} cases for {group_id}")


def main():
    parser = argparse.ArgumentParser(description="autoprompt eval Step2: critic")
    parser.add_argument("--answers-dir", type=str, required=True)
    parser.add_argument("--output-dir", type=str, required=True)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--resumable", "-r", action="store_true")
    parser.add_argument("--max-cases", type=int, default=0)
    parser.add_argument("--group-id", type=str, default=None)
    parser.add_argument("--eval-model", type=str, default="deepseek", choices=list(LLM_OPTIONS.keys()))
    parser.add_argument("--critic-model", type=str, default=None, choices=list(LLM_OPTIONS.keys()), help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.critic_model:
        args.eval_model = args.critic_model

    cfg = LLM_OPTIONS[args.eval_model]
    llm = LLMRequest(model_name=cfg["model_name"], model_api=cfg["api_key"], model_url=cfg["base_url"])
    eval_body = EVAL_SYSTEM_PROMPT_PATH.read_text(encoding="utf-8")
    rule_body = RULE_CONTEXT_PROMPT_PATH.read_text(encoding="utf-8")
    critic = OrderCriticAgent(llm, eval_body, rule_body)

    group_id = args.group_id or DEFAULT_GROUP_ID
    answers_dir = Path(args.answers_dir)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    ap = answers_dir / f"{group_id}_answers.jsonl"
    if not ap.is_file():
        print(f"[ERROR] missing answers: {ap}", file=sys.stderr)
        sys.exit(1)
    evaluate_group(
        group_id=group_id,
        critic_model=args.eval_model,
        answers_path=ap,
        critic=critic,
        output_dir=output_dir,
        workers=args.workers,
        resumable=args.resumable,
        max_cases=args.max_cases,
    )
    print("Step2 done.")


if __name__ == "__main__":
    main()
