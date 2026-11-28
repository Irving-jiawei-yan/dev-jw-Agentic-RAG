"""
Redis 会话管理模块

提供会话创建、消息读写、历史清除、学科偏好设置等功能。
对应技术文档 §3.2 会话管理模块。

Redis Key 设计:
  session:{session_id}:messages  → List (JSON string)   对话历史，TTL 24h
  session:{session_id}:meta      → Hash                  会话元信息，TTL 30d
  session:{session_id}:subject   → String                 学科偏好，TTL 24h

设计要点:
  - 延迟连接: 导入模块时不建连，首次调用时才连接
  - 异常安全: 连接失败时抛出清晰的异常
"""
import json
import logging
import redis as _redis_pkg
from redis.exceptions import RedisError

from config import cfg
from exceptions import ChatError

logger = logging.getLogger(__name__)

TTL_SESSION_META = 30 * 24 * 3600    # 30 天
TTL_MESSAGES = 24 * 3600              # 24 小时


class Cache:
    """Redis 会话管理封装。"""

    def __init__(self):
        self._client: _redis_pkg.Redis | None = None

    def _get_client(self) -> _redis_pkg.Redis:
        """获取 Redis 客户端，首次调用时建立连接。"""
        if self._client is None:
            try:
                self._client = _redis_pkg.Redis(
                    host=cfg.redis_host,
                    port=cfg.redis_port,
                    password=cfg.redis_password,
                    db=cfg.redis_db,
                    decode_responses=True,
                )
            except RedisError as e:
                raise ChatError(f"Redis 连接失败: {e}") from e
        return self._client

    def create_session(self, session_id: str) -> None:
        """
        创建新会话，写入元信息标记。

        对应技术文档 §3.2.2 会话生命周期。
        """
        client = self._get_client()
        client.hset(f"session:{session_id}:meta", mapping={"created": "1"})
        client.expire(f"session:{session_id}:meta", TTL_SESSION_META)

    def session_exists(self, session_id: str) -> bool:
        """检查会话是否已存在。"""
        client = self._get_client()
        return bool(client.exists(f"session:{session_id}:meta"))

    def add_message(self, session_id: str, role: str, content: str) -> None:
        """
        追加一条消息到会话对话历史。

        对应 API: POST /api/chat 的副作用 — 保存问答到 Redis。
        """
        client = self._get_client()
        key = f"session:{session_id}:messages"
        payload = json.dumps({"role": role, "content": content})
        client.rpush(key, payload)
        client.expire(key, TTL_MESSAGES)

    def get_messages(self, session_id: str, offset: int = 0, limit: int = 20) -> list[dict]:
        """
        分页获取会话历史消息。

        对应 API: GET /api/session/{id}/messages?offset=0&limit=20
        返回: [{"role": "user", "content": "..."}, ...]
        """
        client = self._get_client()
        key = f"session:{session_id}:messages"
        start = offset
        end = offset + limit - 1
        raw = client.lrange(key, start, end)
        return [json.loads(r) for r in raw]

    def get_message_count(self, session_id: str) -> int:
        """获取会话消息总数，用于判断 has_more。"""
        client = self._get_client()
        return client.llen(f"session:{session_id}:messages")

    def clear_messages(self, session_id: str) -> None:
        """
        清除会话的全部对话历史。

        对应 API: DELETE /api/session/{id}/messages
        """
        client = self._get_client()
        client.delete(f"session:{session_id}:messages")

    def set_session_subject(self, session_id: str, subject: str) -> None:
        """
        设置会话的学科偏好。

        用于后续 RAG 检索时做 Milvus subject 过滤。
        """
        client = self._get_client()
        client.set(f"session:{session_id}:subject", subject)
        client.expire(f"session:{session_id}:subject", TTL_MESSAGES)

    def get_session_subject(self, session_id: str) -> str | None:
        """获取会话的学科偏好。"""
        client = self._get_client()
        return client.get(f"session:{session_id}:subject")


# 全局单例
cache = Cache()