"""
FastAPI API 路由层。

对应技术文档 §5 API 接口设计。

接口总览:
  POST   /api/chat                — 即时问答
  POST   /api/chat/stream         — SSE 流式问答
  POST   /api/session             — 创建新会话
  GET    /api/session/{id}/messages — 获取会话历史（分页）
  DELETE /api/session/{id}/messages — 清除会话历史
  GET    /api/subjects            — 获取学科列表
  GET    /api/health              — 系统健康检查
"""
import time
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

import rag
import cache
import database
import models
import exceptions
from config import cfg

router = APIRouter(prefix="/api")


# ============ 问答 ============

@router.post("/chat", response_model=models.ApiResponse[models.ChatResponse])
def chat(req: models.ChatRequest):
    """
    即时模式问答 — 一次性返回完整响应。

    对应技术文档 §2.2.2.1 即时回答模式。
    """
    # 问候语识别
    if rag.is_greeting(req.question):
        answer = rag.greeting_reply()
        cache.cache.add_message(req.session_id, "user", req.question)
        cache.cache.add_message(req.session_id, "assistant", answer)
        return models.ApiResponse(data=models.ChatResponse(
            session_id=req.session_id,
            answer=answer,
            sources=[],
            response_time_ms=0,
        ))

    # 学科校验
    if req.subject:
        try:
            rag.validate_subject(req.subject)
        except exceptions.SubjectNotValidError as e:
            raise HTTPException(status_code=400, detail=e.message)

    start = time.monotonic()

    # RAG + LLM
    answer, sources = rag.chat(req.question, subject=req.subject)

    elapsed_ms = int((time.monotonic() - start) * 1000)

    # 保存会话
    cache.cache.add_message(req.session_id, "user", req.question)
    cache.cache.add_message(req.session_id, "assistant", answer)

    # 持久化
    database.db.save_chat_record(
        session_id=req.session_id,
        question=req.question,
        answer=answer,
        subject_code=req.subject,
        response_time_ms=elapsed_ms,
    )

    source_items = [models.ChatSource(**s) for s in sources]
    return models.ApiResponse(data=models.ChatResponse(
        session_id=req.session_id,
        answer=answer,
        sources=source_items,
        response_time_ms=elapsed_ms,
    ))


@router.post("/chat/stream")
def chat_stream(req: models.ChatRequest):
    """
    SSE 流式问答 — 逐步推送 token。

    对应技术文档 §2.2.2.2 流式回答模式。
    """
    # 问候语识别
    if rag.is_greeting(req.question):
        answer = rag.greeting_reply()
        cache.cache.add_message(req.session_id, "user", req.question)
        cache.cache.add_message(req.session_id, "assistant", answer)

        async def _greeting_stream():
            for ch in answer:
                token_data = models.StreamTokenData(token=ch).model_dump_json()
                yield f"event: message\ndata: {token_data}\n\n"
            done_data = models.StreamDoneData(
                session_id=req.session_id, response_time_ms=0,
            ).model_dump_json()
            yield f"event: done\ndata: {done_data}\n\n"

        return StreamingResponse(
            _greeting_stream(),
            media_type="text/event-stream",
        )

    # 学科校验
    if req.subject:
        try:
            rag.validate_subject(req.subject)
        except exceptions.SubjectNotValidError as e:
            raise HTTPException(status_code=400, detail=e.message)

    start = time.monotonic()

    async def _stream():
        answer_parts = []
        try:
            for token in rag.chat_stream(req.question, subject=req.subject):
                answer_parts.append(token)
                token_data = models.StreamTokenData(token=token).model_dump_json()
                yield f"event: message\ndata: {token_data}\n\n"
        except Exception as e:
            error_data = {"error": str(e)}
            yield f"event: error\ndata: {error_data}\n\n"
            return

        elapsed_ms = int((time.monotonic() - start) * 1000)
        answer = "".join(answer_parts)

        # 保存会话
        cache.cache.add_message(req.session_id, "user", req.question)
        cache.cache.add_message(req.session_id, "assistant", answer)

        # 持久化
        database.db.save_chat_record(
            session_id=req.session_id,
            question=req.question,
            answer=answer,
            subject_code=req.subject,
            response_time_ms=elapsed_ms,
        )

        done_data = models.StreamDoneData(
            session_id=req.session_id, response_time_ms=elapsed_ms,
        ).model_dump_json()
        yield f"event: done\ndata: {done_data}\n\n"

    return StreamingResponse(_stream(), media_type="text/event-stream")


# ============ 会话管理 ============

@router.post("/session", response_model=models.ApiResponse[models.SessionResponse])
def create_session():
    """
    创建新会话。

    对应技术文档 §2.1.2.1 会话创建。
    """
    session_id = str(uuid.uuid4())
    cache.cache.create_session(session_id)
    return models.ApiResponse(data=models.SessionResponse(
        session_id=session_id,
        created_at=datetime.now(timezone.utc).isoformat(),
    ))


@router.get("/session/{session_id}/messages")
def get_messages(session_id: str, offset: int = 0, limit: int = 20):
    """
    分页获取会话历史消息。

    对应技术文档 §2.1.2.2 历史查看。
    """
    messages = cache.cache.get_messages(session_id, offset=offset, limit=limit)
    total = cache.cache.get_message_count(session_id)

    items = []
    for msg in messages:
        items.append(models.MessageItem(
            role=msg["role"],
            content=msg["content"],
            timestamp=datetime.now(timezone.utc).isoformat(),
        ))

    return models.ApiResponse(data=models.MessagesResponse(
        messages=items,
        has_more=(offset + limit) < total,
    ))


@router.delete("/session/{session_id}/messages")
def delete_messages(session_id: str):
    """
    清除会话的全部对话历史。

    对应技术文档 §2.1.2.3 历史清除。
    """
    cache.cache.clear_messages(session_id)
    return models.ApiResponse(data=None)


# ============ 学科列表 ============

@router.get("/subjects", response_model=models.ApiResponse[models.SubjectsResponse])
def get_subjects():
    """
    获取所有启用状态的学科。

    对应技术文档 §2.3.2 学科管理。
    """
    rows = database.db.get_subjects()
    items = [
        models.SubjectItem(
            code=row["code"],
            name=row["name"],
            status=row["is_active"],
        )
        for row in rows
    ]
    return models.ApiResponse(data=models.SubjectsResponse(subjects=items))


# ============ 健康检查 ============

@router.get("/health", response_model=models.ApiResponse[models.HealthResponse])
def health_check():
    """
    系统健康检查，返回各组件连接状态和延迟。

    对应技术文档 §2.3.1 系统状态监控。
    """
    components: dict[str, models.ComponentStatus] = {}
    overall_status = "healthy"

    # MySQL
    try:
        t0 = time.monotonic()
        conn = database.db._get_conn()
        cur = conn.cursor()
        cur.execute("SELECT 1")
        cur.fetchall()
        cur.close()
        latency = int((time.monotonic() - t0) * 1000)
        components["mysql"] = models.ComponentStatus(status="connected", latency_ms=latency)
    except Exception as e:
        components["mysql"] = models.ComponentStatus(status="error")
        overall_status = "degraded"

    # Redis
    try:
        t0 = time.monotonic()
        client = cache.cache._get_client()
        client.ping()
        latency = int((time.monotonic() - t0) * 1000)
        components["redis"] = models.ComponentStatus(status="connected", latency_ms=latency)
    except Exception as e:
        components["redis"] = models.ComponentStatus(status="error")
        overall_status = "degraded"

    # Milvus
    try:
        from pymilvus import Collection, utility
        import vector_db
        vector_db._connect()  # 确保连接已建立
        t0 = time.monotonic()
        if utility.has_collection(cfg.milvus_collection):
            col = Collection(cfg.milvus_collection)
            col.load()
        latency = int((time.monotonic() - t0) * 1000)
        components["milvus"] = models.ComponentStatus(status="connected", latency_ms=latency)
    except Exception:
        components["milvus"] = models.ComponentStatus(status="error")
        overall_status = "degraded"

    # LLM
    try:
        import llm_client
        llm_client._get_client()
        components["llm"] = models.ComponentStatus(status="available")
    except Exception as e:
        components["llm"] = models.ComponentStatus(status="error")
        overall_status = "degraded"

    return models.ApiResponse(data=models.HealthResponse(
        status=overall_status,
        components=components,
    ))
