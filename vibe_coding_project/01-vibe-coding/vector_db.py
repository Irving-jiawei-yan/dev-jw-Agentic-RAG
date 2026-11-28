"""
Milvus 向量检索模块

连接 Milvus 服务，提供向量相似度检索能力。
对应技术文档 §3.1 RAG 检索管道。

集合配置 (来自 config.ini):
  database:   itcast
  collection: edurag_bj29

集合 Schema:
  id         → INT64  (Primary Key)         子块唯一标识
  embedding  → FLOAT_VECTOR (dim=1536)      子块文本向量
  child_text → VARCHAR(65535)                子块文本内容
  parent_id  → INT64                        关联的父块 ID
  subject    → VARCHAR(50)                  学科标签
  metadata   → JSON                        扩展元数据

设计要点:
  - 延迟连接: 导入模块时不建连，首次调用时才连接
  - 异常包装: 将 Milvus 异常转为 RetrieverError
"""
import logging
from pymilvus import connections, Collection
from pymilvus.exceptions import MilvusException

from config import cfg
from exceptions import RetrieverError

logger = logging.getLogger(__name__)

# 连接参数 — 延迟初始化，不在此处调 connect()
_MILVUS_HOST = cfg.milvus_host
_MILVUS_PORT = cfg.milvus_port
_MILVUS_DB = cfg.milvus_database
_COLLECTION_NAME = cfg.milvus_collection

_CONNECTED = False


def _connect():
    """延迟建立 Milvus 连接。"""
    global _CONNECTED
    if _CONNECTED:
        return
    try:
        connections.connect(
            alias="default",
            host=_MILVUS_HOST,
            port=_MILVUS_PORT,
            db_name=_MILVUS_DB,
        )
        _CONNECTED = True
    except MilvusException as e:
        raise RetrieverError(f"Milvus 连接失败: {e}") from e


class VectorStore:
    """Milvus 向量检索封装。"""

    def search(
        self,
        query_embedding: list[float],
        top_k: int,
        subject: str | None = None,
    ) -> list[dict]:
        """
        在 Milvus 集合中检索与查询向量最相似的子块。

        对应技术文档 §3.1.2 检索流程 步骤 [2]:
          Milvus 向量检索 → Top-K (k=10) 个子块

        参数:
            query_embedding: 查询文本的向量表示 (list[float], dim=1536)
            top_k:           返回的最近邻数量，通常取 retrieval_k=10
            subject:         学科过滤条件，如 "ai"，为 None 时全学科检索

        返回:
            list[dict] 检索结果列表，按相似度降序:
            [{"id": ..., "parent_id": ..., "child_text": ..., "subject": ..., "distance": ...}]

        检索参数:
            metric_type: IP (内积相似度)
            nprobe:      16 (IVF_FLAT 探测数)
        """
        _connect()
        try:
            col = Collection(_COLLECTION_NAME)
            col.load()

            expr = f"subject == '{subject}'" if subject else None

            results = col.search(
                data=[query_embedding],
                anns_field="embedding",
                param={"metric_type": "IP", "params": {"nprobe": 16}},
                limit=top_k,
                output_fields=["id", "parent_id", "child_text", "subject"],
                expr=expr,
            )

            hits = []
            for hit in results[0]:
                hits.append({
                    "id": hit.id,
                    "parent_id": hit.entity.get("parent_id"),
                    "child_text": hit.entity.get("child_text"),
                    "subject": hit.entity.get("subject"),
                    "distance": hit.distance,
                })
            return hits
        except MilvusException as e:
            raise RetrieverError(f"Milvus 检索失败: {e}") from e


# 全局单例
vector_store = VectorStore()