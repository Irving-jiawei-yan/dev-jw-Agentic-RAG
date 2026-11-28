"""
DashScope Embedding 向量化服务。

负责将文本转换为向量，供 Milvus 检索使用。
对应技术文档 §3.1.2 检索流程 步骤 [1]。

设计要点:
  - 使用 OpenAI 兼容接口调用 DashScope embedding 模型
  - 延迟初始化 OpenAI client
"""
import os
from openai import OpenAI

from config import cfg
from exceptions import RetrieverError

EMBEDDING_MODEL = "text-embedding-v4"
EMBEDDING_DIM = 1024

_client: OpenAI | None = None


def _get_client() -> OpenAI:
    """延迟初始化 OpenAI 客户端。"""
    global _client
    if _client is None:
        api_key = os.environ.get("DASHSCOPE_API_KEY")
        if not api_key:
            raise RetrieverError("环境变量 DASHSCOPE_API_KEY 未设置")
        _client = OpenAI(
            api_key=api_key,
            base_url=cfg.llm_base_url,
        )
    return _client


def get_embedding(text: str) -> list[float]:
    """
    将文本向量化。

    参数:
        text: 待向量化的文本

    返回:
        list[float] 向量表示
    """
    client = _get_client()
    try:
        resp = client.embeddings.create(
            model=EMBEDDING_MODEL,
            input=text,
        )
        return resp.data[0].embedding
    except Exception as e:
        raise RetrieverError(f"Embedding 向量化失败: {e}") from e