"""
RAG 核心检索管道 — 编排层

串联完整流程:
  [1] Embedding 向量化
  [2] Milvus 向量检索 → Top-K 子块
  [3] MySQL 查询父块
  [4] 去重 → Top-M 父块
  [5] 组装上下文 → LLM 生成

对应技术文档 §3.1.2 检索流程、§3.3.1 请求处理流程。
"""
import logging
import random

from config import cfg
from exceptions import (
    ChatError,
    EmptyQuestionError,
    RetrieverError,
    LLMCallError,
    SubjectNotValidError,
)
import embedding_service
import vector_db
import database
import llm_client

logger = logging.getLogger(__name__)


# ============ 问候语识别 ============

GREETING_KEYWORDS = [
    "你好", "您好", "hello", "hi", "hey",
    "早上好", "中午好", "晚上好",
    "在吗", "在不在", "有人吗",
]

GREETING_RESPONSES = [
    "你好！我是黑马程序员智能助手，很高兴为你服务。有什么学习上的问题可以问我~",
    "同学你好！有什么我可以帮你的吗？",
    "你好呀，我是你的学习助手，随时为你解答 IT 学习中的问题~",
]


def is_greeting(text: str) -> bool:
    """
    判断用户输入是否为问候语。

    对应技术文档 §3.3.1 步骤 [1]: 问候语识别 (规则匹配)。
    如果是问候语，直接返回友好回复，不触发 RAG/LLM。
    """
    text_lower = text.lower().strip()
    return any(kw in text_lower for kw in GREETING_KEYWORDS)


def greeting_reply() -> str:
    """随机返回一条问候语回复。"""
    return random.choice(GREETING_RESPONSES)


# ============ 学科校验 ============

def validate_subject(subject: str) -> None:
    """
    校验学科是否在有效范围内，非法则抛出 SubjectNotValidError。

    对应技术文档 §3.3.1 步骤 [2]: 学科过滤。
    """
    if subject not in cfg.valid_sources:
        raise SubjectNotValidError(subject)


# ============ 上下文检索 ============

def retrieve_context(
    question: str,
    subject: str | None = None,
) -> tuple[str, list[dict]]:
    """
    执行完整 RAG 检索流程，返回组装好的上下文文本。

    流程:
      [1] 问题向量化
      [2] Milvus 检索 Top-K 子块
      [3] MySQL 查询对应父块
      [4] 去重取 Top-M 父块
      [5] 拼接为 LLM 参考信息文本

    参数:
        question: 用户问题
        subject:  学科过滤（可选）

    返回:
        (context_text, sources)
        - context_text: 拼接后的父块文本，供 LLM 参考
        - sources:      溯源信息列表，供前端展示
    """
    # [1] Embedding 向量化
    try:
        query_vec = embedding_service.get_embedding(question)
    except RetrieverError as e:
        logger.error("问题向量化失败: %s", e)
        raise

    # [2] Milvus 向量检索 → Top-K 子块
    try:
        hits = vector_db.vector_store.search(
            query_vec, top_k=cfg.retrieval_k, subject=subject,
        )
    except RetrieverError as e:
        logger.error("Milvus 检索失败: %s", e)
        raise

    if not hits:
        return "", []

    # [3] MySQL 查询对应父块
    parent_ids = list({h["parent_id"] for h in hits if h["parent_id"]})
    parent_chunks = database.db.get_parent_chunks_by_ids(parent_ids)
    chunk_map = {c["id"]: c for c in parent_chunks}

    # [4] 去重 + 保留 Top-M 父块
    seen: set[int] = set()
    unique_parents: list[dict] = []
    for hit in hits:
        pid = hit["parent_id"]
        if pid and pid not in seen and pid in chunk_map:
            seen.add(pid)
            unique_parents.append(chunk_map[pid])
            if len(unique_parents) >= cfg.retrieval_m:
                break

    # [5] 组装上下文
    context_parts = []
    sources = []
    for i, chunk in enumerate(unique_parents, 1):
        context_parts.append(f"【参考资料 {i}】\n{chunk['content']}")
        sources.append({
            "parent_id": chunk["id"],
            "subject": chunk["subject_code"],
            "content": chunk["content"][:100] + "...",
        })

    context_text = "\n\n".join(context_parts)
    return context_text, sources


# ============ 问答 ============

def _build_system_prompt(subject: str | None) -> str:
    """构建带学科信息的系统 Prompt。"""
    subject_name = subject or "全学科"
    return (
        "你是一个专业的 IT 教育智能助手，服务于黑马程序员的学员。\n"
        "请基于以下参考信息回答问题。如果参考信息中没有相关内容，\n"
        "请根据自己的知识回答，并说明\"根据现有资料有限...\"。\n"
        f"\n学科领域：{subject_name}"
    )


def chat(question: str, subject: str | None = None) -> tuple[str, list[dict]]:
    """
    即时模式 RAG 问答。

    对应技术文档 §2.2.2.1 即时回答模式。

    参数:
        question: 用户问题
        subject:  学科标签（可选）

    返回:
        (answer, sources)
    """
    if not question.strip():
        raise EmptyQuestionError()

    context_text, sources = retrieve_context(question, subject)

    system_prompt = _build_system_prompt(subject)
    answer = llm_client.chat(question, context_text, system_prompt)
    return answer, sources


def chat_stream(question: str, subject: str | None = None):
    """
    流式模式 RAG 问答。

    对应技术文档 §2.2.2.2 流式回答模式。
    yield 逐 token 生成 LLM 响应。
    """
    if not question.strip():
        raise EmptyQuestionError()

    context_text, _ = retrieve_context(question, subject)
    system_prompt = _build_system_prompt(subject)
    yield from llm_client.chat_stream(question, context_text, system_prompt)