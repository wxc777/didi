# -*- coding: utf-8 -*-
"""OpenAI 兼容 LLM 客户端封装。"""

from __future__ import annotations

import httpx
from openai import OpenAI


class LLMRequest:
    def __init__(self, model_name, model_api, model_url):
        self.model_name = model_name
        self.client = OpenAI(
            api_key=model_api,
            base_url=model_url,
            http_client=httpx.Client(
                trust_env=False,
                timeout=300.0,
            ),
        )

    def create_chat_completion(
        self,
        messages,
        temperature=0.6,
        max_tokens=10000,
        stream=False,
        extra_body=None,
        response_format=None,
        tools=None,
        tool_choice=None,
        parallel_tool_calls=None,
    ):
        request_kwargs = {
            "model": self.model_name,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": stream,
            "extra_body": extra_body or {},
            "response_format": response_format,
            "tools": tools,
            "tool_choice": tool_choice,
        }
        if parallel_tool_calls is not None:
            request_kwargs["parallel_tool_calls"] = parallel_tool_calls

        return self.client.chat.completions.create(**request_kwargs)

    def get_llm_resp(
        self,
        messages,
        temperature=0.6,
        max_tokens=10000,
        stream=False,
        extra_body=None,
        response_format=None,
        tools=None,
        tool_choice=None,
        parallel_tool_calls=None,
    ):
        try:
            response = self.create_chat_completion(
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=stream,
                extra_body=extra_body,
                response_format=response_format,
                tools=tools,
                tool_choice=tool_choice,
                parallel_tool_calls=parallel_tool_calls,
            )

            answer = ""
            think_content = ""
            finish_reason = None

            if stream:
                for event in response:
                    if not getattr(event, "choices", None):
                        continue

                    choice = event.choices[0]
                    delta = getattr(choice, "delta", None)
                    if not delta:
                        continue
                    if hasattr(choice, "finish_reason"):
                        finish_reason = choice.finish_reason
                    content = getattr(delta, "content", None)
                    reasoning = getattr(delta, "reasoning_content", None)

                    if content:
                        print(content, end="", flush=True)
                        answer += content
                    if reasoning:
                        print(reasoning, end="", flush=True)
                        think_content += reasoning
                print()
            else:
                answer = response.choices[0].message.content or ""
                try:
                    think_content = response.choices[0].message.reasoning_content
                except Exception:
                    think_content = ""
                finish_reason = response.choices[0].finish_reason
            return answer, think_content, finish_reason

        except Exception as e:
            print(f"get_llm_resp Error: {e}")
            return None, None, None
