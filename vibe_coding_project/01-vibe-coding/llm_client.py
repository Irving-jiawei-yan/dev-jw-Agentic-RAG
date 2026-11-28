"""
LLM 调用模块

通过 OpenAI 兼容接口调用 DashScope 千问模型，提供即时和流式两种问答模式。
对应技术文档 §3.3 智能问答模块。

LLM 调用配置 (§3.3.3):
  model:      qwen-3.6
  base_url:   https://dashscope.aliyuncs.com/compatible-mode/v1
  温度:       0.7
  最大 tokens: 2048

API Key: 从环境变量 DASHSCOPE_API_KEY 读取

系统 Prompt 模板 (§3.3.2):
  你是一个专业的 IT 教育智能助手，服务于黑马程序员的学员。
  请基于以下参考信息回答问题。如果参考信息中没有相关内容，
  请根据自己的知识回答，并说明"根据现有资料有限..."。

设计要点:
  - 延迟初始化 OpenAI client
  - 异常包装为 LLMCallError
  - 即时 / 流式两种模式
"""
import os
import logging
from openai import OpenAI
from openai import APIError

from config import cfg
from exceptions import LLMCallError

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "你是一个专业的 IT 教育智能助手，服务于黑马程序员的学员。\n"
    "请基于以下参考信息回答问题。如果参考信息中没有相关内容，\n"
    "请根据自己的知识回答，并说明\"根据现有资料有限...\"。"
)

_client: OpenAI | None = None


def _get_client() -> OpenAI:
    """延迟初始化 OpenAI 客户端。"""
    global _client
    if _client is None:
        api_key = os.environ.get("DASHSCOPE_API_KEY")
        if not api_key:
            raise LLMCallError("环境变量 DASHSCOPE_API_KEY 未设置")
        _client = OpenAI(
            api_key=api_key,
            base_url=cfg.llm_base_url,
        )
    return _client


def _build_messages(
    system_prompt: str,
    user_question: str,
    context_text: str,
) -> list[dict]:
    """
    组装 LLM 对话消息列表。

    对应技术文档 §3.3.2 Prompt 模板。
    """
    return [
        {"role": "system", "content": system_prompt},
        {
            "role": "user",
            "content": f"参考信息：\n{context_text}\n\n问题：{user_question}",
        },
    ]


def chat(
    user_question: str,
    context_text: str,
    system_prompt: str | None = None,
) -> str:
    """
    即时模式问答 — 一次性返回完整响应。

    对应技术文档 §2.2.2.1 即时回答模式。
    对应 API: POST /api/chat
    """
    if system_prompt is None:
        system_prompt = SYSTEM_PROMPT

    client = _get_client()
    messages = _build_messages(system_prompt, user_question, context_text)

    try:
        resp = client.chat.completions.create(
            model=cfg.llm_model,
            messages=messages,
            temperature=0.7,
            max_tokens=2048,
        )
    except APIError as e:
        raise LLMCallError(f"LLM 调用失败: {e}") from e

    return resp.choices[0].message.content


def chat_stream(
    user_question: str,
    context_text: str,
    system_prompt: str | None = None,
):
    """
    流式模式问答 — yield 逐 token 生成响应。

    对应技术文档 §2.2.2.2 流式回答模式。
    对应 API: POST /api/chat/stream (SSE)
    """
    if system_prompt is None:
        system_prompt = SYSTEM_PROMPT

    client = _get_client()
    messages = _build_messages(system_prompt, user_question, context_text)

    try:
        resp = client.chat.completions.create(
            model=cfg.llm_model,
            messages=messages,
            temperature=0.7,
            max_tokens=2048,
            stream=True,
        )
    except APIError as e:
        raise LLMCallError(f"LLM 流式调用失败: {e}") from e

    for chunk in resp:
        delta = chunk.choices[0].delta
        if delta.content:
            yield delta.content