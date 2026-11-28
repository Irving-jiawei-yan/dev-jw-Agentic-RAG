"""
MySQL 数据访问层

连接 subjects_kg 数据库，提供学科查询、知识块检索、对话记录持久化。
对应技术文档 §3.4 MySQL 数据模型。

核心表:
  - subject          学科表 (code, name, status)
  - knowledge_chunk  知识块表 (父块文本, ≤1200 chars)
  - chat_record      对话记录表 (用于性能指标采集)

设计要点:
  - 延迟连接: 导入模块时不建连，首次调用时才连接
  - 自动重连: 连接断开时自动尝试重连
  - 异常包装: 将底层 MySQL 异常转为 RetrieverError 等上层异常
"""
import logging
import mysql.connector as mc
from mysql.connector import Error as MySQLError

from config import cfg
from exceptions import RetrieverError

logger = logging.getLogger(__name__)


class Database:
    """MySQL 数据库访问封装。"""

    def __init__(self):
        self._conn = None

    def _get_conn(self):
        """获取可用连接，首次调用或断开时自动重连。"""
        if self._conn is None or not self._conn.is_connected():
            try:
                self._conn = mc.connect(
                    host=cfg.mysql_host,
                    user=cfg.mysql_user,
                    password=cfg.mysql_password,
                    database=cfg.mysql_database,
                )
            except MySQLError as e:
                raise RetrieverError(f"MySQL 连接失败: {e}") from e
        return self._conn

    def get_subjects(self) -> list[dict]:
        """
        查询所有启用状态的学科。

        对应 API: GET /api/subjects
        返回: [{"code": "ai", "name": "人工智能", "status": 1}, ...]
        """
        conn = self._get_conn()
        try:
            cur = conn.cursor(dictionary=True)
            cur.execute("SELECT code, name, is_active FROM subject WHERE is_active = 1")
            rows = cur.fetchall()
            cur.close()
            return rows
        except MySQLError as e:
            raise RetrieverError(f"查询学科列表失败: {e}") from e

    def get_parent_chunks_by_ids(self, parent_ids: list[int]) -> list[dict]:
        """
        根据父块 ID 列表批量查询知识块内容。

        用于 RAG 检索流程 [3]: Milvus 检索到子块后，通过 parent_id
        关联查询父块文本，作为返回给 LLM 的上下文。

        参数:
            parent_ids: 父块 ID 列表，如 [1024, 1025, 1026]

        返回:
            [{"id": 1024, "subject_code": "ai", "content": "...", "source": "..."}, ...]
        """
        if not parent_ids:
            return []

        conn = self._get_conn()
        try:
            placeholders = ",".join(["%s"] * len(parent_ids))
            cur = conn.cursor(dictionary=True)
            cur.execute(
                f"SELECT id, subject_code, content, source "
                f"FROM knowledge_chunk WHERE id IN ({placeholders})",
                parent_ids,
            )
            rows = cur.fetchall()
            cur.close()
            return rows
        except MySQLError as e:
            raise RetrieverError(f"查询知识块失败: {e}") from e

    def save_parent_chunk(
        self,
        parent_id: int,
        subject_code: str,
        content: str,
        source: str,
        level: int = 1,
    ) -> None:
        """
        保存父块到 knowledge_chunk 表。

        对应技术文档 §3.1.1 父子分块策略 — 父块存储于 MySQL。

        参数:
            parent_id:     父块唯一标识（由调用方生成）
            subject_code:  学科编码
            content:       父块文本内容
            source:        来源文件名
            level:         知识层级
        """
        conn = self._get_conn()
        try:
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO knowledge_chunk (id, subject_code, content, source, level) "
                "VALUES (%s, %s, %s, %s, %s)",
                (parent_id, subject_code, content, source, level),
            )
            conn.commit()
            cur.close()
        except MySQLError as e:
            raise RetrieverError(f"保存知识块失败: {e}") from e

    def save_chat_record(
        self,
        session_id: str,
        question: str,
        answer: str,
        subject_code: str | None,
        response_time_ms: int,
    ) -> None:
        """
        持久化单条对话记录到 chat_record 表。

        对应技术文档 §10.2 性能指标采集。
        """
        conn = self._get_conn()
        try:
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO chat_record "
                "(session_id, user_question, assistant_answer, subject_code, response_time_ms) "
                "VALUES (%s, %s, %s, %s, %s)",
                (session_id, question, answer, subject_code, response_time_ms),
            )
            conn.commit()
            cur.close()
        except MySQLError as e:
            logger.error("保存对话记录失败: %s", e)


# 全局单例
db = Database()