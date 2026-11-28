"""
Pydantic 请求 / 响应数据模型。

对应技术文档 §5 API 接口设计。
"""
from pydantic import BaseModel, Field
from typing import Any


# ============ 通用响应 ============

class ApiResponse[T](BaseModel):
    """统一响应体。"""
    code: int = Field(default=0, description="错误码，0 表示成功")
    message: str = Field(default="success", description="提示信息")
    data: T | None = Field(default=None, description="响应数据")


# ============ 问答接口 ============

class ChatRequest(BaseModel):
    """问答请求。

    对应 POST /api/chat 和 POST /api/chat/stream。
    """
    session_id: str = Field(description="会话 ID")
    question: str = Field(min_length=1, description="用户问题")
    subject: str | None = Field(default=None, description="学科标签（可选）")


class ChatSource(BaseModel):
    """溯源信息。"""
    parent_id: int | None = Field(description="父块 ID")
    subject: str | None = Field(description="学科标签")
    content: str = Field(description="内容摘要")


class ChatResponse(BaseModel):
    """问答响应。"""
    session_id: str = Field(description="会话 ID")
    answer: str = Field(description="助手回答")
    sources: list[ChatSource] = Field(default_factory=list, description="溯源信息")
    response_time_ms: int = Field(description="响应耗时（毫秒）")


class StreamDoneData(BaseModel):
    """流式输出完成信号。"""
    session_id: str = Field(description="会话 ID")
    response_time_ms: int = Field(description="响应耗时（毫秒）")


class StreamTokenData(BaseModel):
    """流式输出 token。"""
    token: str = Field(description="当前文本片段")


# ============ 会话管理 ============

class SessionResponse(BaseModel):
    """创建会话响应。"""
    session_id: str = Field(description="会话 ID")
    created_at: str = Field(description="创建时间")


class MessageItem(BaseModel):
    """单条消息。"""
    role: str = Field(description="角色：user / assistant")
    content: str = Field(description="消息内容")
    timestamp: str = Field(description="时间戳")


class MessagesResponse(BaseModel):
    """会话历史响应。"""
    messages: list[MessageItem] = Field(default_factory=list)
    has_more: bool = Field(description="是否还有更多历史")


# ============ 学科列表 ============

class SubjectItem(BaseModel):
    """学科信息。"""
    code: str = Field(description="学科编码")
    name: str = Field(description="学科名称")
    status: int = Field(description="状态：1-启用 0-禁用")


class SubjectsResponse(BaseModel):
    """学科列表响应。"""
    subjects: list[SubjectItem] = Field(default_factory=list)


# ============ 健康检查 ============

class ComponentStatus(BaseModel):
    """组件状态。"""
    status: str = Field(description="connected / available / error")
    latency_ms: int | None = Field(default=None, description="延迟（毫秒）")


class HealthResponse(BaseModel):
    """健康检查响应。"""
    status: str = Field(description="healthy / degraded / unhealthy")
    components: dict[str, ComponentStatus] = Field(description="各组件状态")
