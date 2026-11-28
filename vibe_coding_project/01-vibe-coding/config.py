"""
统一配置加载模块

从 documents/config.ini 读取所有组件配置。
对应技术文档 §7 配置说明。
"""
import os
import configparser
from ast import literal_eval

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "documents", "config.ini")


class AppConfig:
    """应用配置对象，避免字典 key 和 import 名冲突。"""

    def __init__(self, path: str):
        self._cp = configparser.ConfigParser()
        self._cp.read(path, encoding="utf-8")

    # ---- 属性访问 ----

    @property
    def mysql_host(self) -> str:
        return self._cp.get("mysql", "host")

    @property
    def mysql_user(self) -> str:
        return self._cp.get("mysql", "user")

    @property
    def mysql_password(self) -> str:
        return self._cp.get("mysql", "password")

    @property
    def mysql_database(self) -> str:
        return self._cp.get("mysql", "database")

    @property
    def redis_host(self) -> str:
        return self._cp.get("redis", "host")

    @property
    def redis_port(self) -> int:
        return self._cp.getint("redis", "port")

    @property
    def redis_password(self) -> str:
        return self._cp.get("redis", "password")

    @property
    def redis_db(self) -> int:
        return self._cp.getint("redis", "db")

    @property
    def milvus_host(self) -> str:
        return self._cp.get("milvus", "host")

    @property
    def milvus_port(self) -> int:
        return self._cp.getint("milvus", "port")

    @property
    def milvus_database(self) -> str:
        return self._cp.get("milvus", "database_name")

    @property
    def milvus_collection(self) -> str:
        return self._cp.get("milvus", "collection_name")

    @property
    def llm_model(self) -> str:
        return self._cp.get("llm", "model")

    @property
    def llm_base_url(self) -> str:
        return self._cp.get("llm", "dashscope_base_url")

    @property
    def retrieval_parent_chunk_size(self) -> int:
        return self._cp.getint("retrieval", "parent_chunk_size")

    @property
    def retrieval_child_chunk_size(self) -> int:
        return self._cp.getint("retrieval", "child_chunk_size")

    @property
    def retrieval_chunk_overlap(self) -> int:
        return self._cp.getint("retrieval", "chunk_overlap")

    @property
    def retrieval_k(self) -> int:
        return self._cp.getint("retrieval", "retrieval_k")

    @property
    def retrieval_m(self) -> int:
        return self._cp.getint("retrieval", "candidate_m")

    @property
    def valid_sources(self) -> list[str]:
        raw = self._cp.get("app", "valid_sources")
        return literal_eval(raw)

    @property
    def customer_service_phone(self) -> str:
        return self._cp.get("app", "customer_service_phone")

    @property
    def log_file(self) -> str:
        return self._cp.get("logger", "log_file")


cfg = AppConfig(CONFIG_PATH)