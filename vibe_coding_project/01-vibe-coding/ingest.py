"""
数据入库脚本 — 文档分块 + Embedding + 写入 Milvus / MySQL

对应技术文档 §3.1.1 父子分块策略:
  Parent Chunk (size=1200, overlap=50) → 存入 MySQL
  Child Chunk  (size=300,  overlap=50) → Embedding → 存入 Milvus

对应技术文档 §3.1.2 检索流程:
  子块检索 → 通过 parent_id 查父块 → 组装 LLM 上下文

用法:
  conda activate edu-rag
  export DASHSCOPE_API_KEY=sk-xxx
  python ingest.py

  # 指定学科和目录
  python ingest.py --subject ai --data-dir documents/data/ai_data

  # 仅创建 Milvus collection 不写数据
  python ingest.py --init-collection
"""
import argparse
import logging
import os
import sys
import uuid

import docx
from PyPDF2 import PdfReader

from config import cfg
import embedding_service
import exceptions

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)


# ============ 文档解析 ============

def parse_docx(path: str) -> str:
    """提取 DOCX 全文文本（按段落顺序拼接）。"""
    doc = docx.Document(path)
    paragraphs = []
    for p in doc.paragraphs:
        text = p.text.strip()
        if text:
            paragraphs.append(text)
    return "\n".join(paragraphs)


def parse_pdf(path: str) -> str:
    """提取 PDF 全文文本（按页顺序拼接）。"""
    reader = PdfReader(path)
    pages = []
    for page in reader.pages:
        text = page.extract_text()
        if text and text.strip():
            pages.append(text.strip())
    return "\n".join(pages)


def extract_text(file_path: str) -> str:
    """根据文件后缀选择解析器。"""
    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".docx":
        return parse_docx(file_path)
    elif ext == ".pdf":
        return parse_pdf(file_path)
    else:
        raise ValueError(f"不支持的文件格式: {ext}")


# ============ 父子分块 ============

def chunk_parent_child(
    text: str,
    parent_size: int,
    child_size: int,
    overlap: int,
) -> list[tuple[str, list[str]]]:
    """
    父子双层分块。

    先将全文切分为父块（大块），再将每个父块切分为子块（小块）。
    子块用于向量化检索，父块作为返回给 LLM 的完整上下文。

    参数:
        text:        完整文本
        parent_size: 父块字符数
        child_size:  子块字符数
        overlap:     相邻块重叠字符数

    返回:
        [(parent_text, [child_1, child_2, ...]), ...]
    """

    def _split(text: str, size: int, overlap: int) -> list[str]:
        """按字符数滑动窗口切分文本。"""
        chunks = []
        start = 0
        while start < len(text):
            end = start + size
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            start = end - overlap if end < len(text) else len(text)
            if start >= len(text) - 1:
                break
        return chunks

    parents = _split(text, parent_size, overlap)
    result = []
    for parent in parents:
        children = _split(parent, child_size, overlap)
        if not children:
            children = [parent]  # 如果父块太小，自身作为子块
        result.append((parent, children))
    return result


# ============ Milvus Collection 初始化 ============

def init_collection():
    """
    创建 Milvus Collection（如果不存在）。

    Schema:
      id         → INT64  (Primary Key, AutoID)
      embedding  → FLOAT_VECTOR (dim=1536)
      child_text → VARCHAR(65535)
      parent_id  → INT64
      subject    → VARCHAR(50)
      metadata   → JSON
    """
    from pymilvus import connections, Collection, FieldSchema, CollectionSchema, DataType, utility

    connections.connect(
        alias="default",
        host=cfg.milvus_host,
        port=cfg.milvus_port,
        db_name=cfg.milvus_database,
    )

    if utility.has_collection(cfg.milvus_collection):
        logger.info("Collection %s 已存在，跳过创建", cfg.milvus_collection)
        return

    fields = [
        FieldSchema(name="id", dtype=DataType.INT64, is_primary=True, auto_id=True),
        FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=1024),
        FieldSchema(name="child_text", dtype=DataType.VARCHAR, max_length=65535),
        FieldSchema(name="parent_id", dtype=DataType.INT64),
        FieldSchema(name="subject", dtype=DataType.VARCHAR, max_length=50),
        FieldSchema(name="metadata", dtype=DataType.JSON),
    ]
    schema = CollectionSchema(fields, description="EduRAG child chunks")
    col = Collection(cfg.milvus_collection, schema)

    # 创建向量索引
    index_params = {
        "index_type": "IVF_FLAT",
        "metric_type": "IP",
        "params": {"nlist": 1024},
    }
    col.create_index("embedding", index_params)
    logger.info("Collection %s 创建成功", cfg.milvus_collection)


# ============ 数据写入 ============

def ingest(
    data_dir: str,
    subject: str,
    batch_size: int = 10,
):
    """
    扫描目录下所有支持的文件，分块后写入 Milvus + MySQL。

    流程:
      1. 解析文档 → 全文文本
      2. 父子分块
      3. 父块写入 MySQL (knowledge_chunk 表)
      4. 子块向量化 → 批量写入 Milvus
    """
    from pymilvus import connections, Collection
    import database

    # 连接 Milvus
    connections.connect(
        alias="default",
        host=cfg.milvus_host,
        port=cfg.milvus_port,
        db_name=cfg.milvus_database,
    )
    col = Collection(cfg.milvus_collection)
    col.load()

    # 扫描文件
    files = []
    for fname in os.listdir(data_dir):
        ext = os.path.splitext(fname)[1].lower()
        if ext in (".docx", ".pdf"):
            files.append(os.path.join(data_dir, fname))

    if not files:
        logger.warning("目录 %s 下没有找到 .docx 或 .pdf 文件", data_dir)
        return

    logger.info("找到 %d 个文件，开始入库", len(files))

    total_parents = 0
    total_children = 0

    for file_path in files:
        fname = os.path.basename(file_path)
        logger.info("--- 处理文件: %s ---", fname)

        # [1] 解析文档
        text = extract_text(file_path)
        logger.info("  提取文本 %d 字符", len(text))

        # [2] 父子分块
        blocks = chunk_parent_child(
            text,
            parent_size=cfg.retrieval_parent_chunk_size,
            child_size=cfg.retrieval_child_chunk_size,
            overlap=cfg.retrieval_chunk_overlap,
        )
        logger.info("  分为 %d 个父块", len(blocks))

        # [3] 父块写入 MySQL
        for parent_text, children in blocks:
            parent_id =  uuid.uuid4().int % (2**62) # 确保在 MySQL BIGINT SIGNED 范围内
            try:
                database.db.save_parent_chunk(
                    parent_id=parent_id,
                    subject_code=subject,
                    content=parent_text,
                    source=fname,
                )
            except Exception as e:
                logger.error("  父块写入 MySQL 失败: %s", e)
                continue

            total_parents += 1

            # [4] 子块批量向量化 → 写入 Milvus
            child_embeddings = []
            child_texts = []
            child_parent_ids = []

            for child_text in children:
                try:
                    vec = embedding_service.get_embedding(child_text)
                    child_embeddings.append(vec)
                    child_texts.append(child_text)
                    child_parent_ids.append(parent_id)
                except Exception as e:
                    logger.error("  子块向量化失败: %s", e)

            if child_embeddings:
                # 批量插入 Milvus
                entities = [
                    child_embeddings,
                    child_texts,
                    child_parent_ids,
                    [subject] * len(child_embeddings),
                    [{"source": fname, "offset": i} for i in range(len(child_embeddings))],
                ]
                col.insert(entities)
                col.flush()
                total_children += len(child_embeddings)
                logger.info("  子块 %d 个已写入 Milvus", len(child_embeddings))

    logger.info("=" * 40)
    logger.info("入库完成: %d 个父块, %d 个子块", total_parents, total_children)


# ============ 查询接口 ============

def query(question: str, subject: str | None = None, top_k: int = 5):
    """
    查询接口 — 向量检索 + 返回父块上下文。

    流程:
      1. 问题向量化
      2. Milvus 检索 Top-K 子块
      3. 通过 parent_id 查 MySQL 获取父块全文
      4. 返回父块上下文

    参数:
        question: 用户问题
        subject:  学科过滤（可选）
        top_k:    检索数量

    返回:
        list[dict] 结果列表，每项包含 context、subject、source 等
    """
    from pymilvus import connections, Collection
    import database

    connections.connect(
        alias="default",
        host=cfg.milvus_host,
        port=cfg.milvus_port,
        db_name=cfg.milvus_database,
    )
    col = Collection(cfg.milvus_collection)
    col.load()

    # [1] 向量化
    query_vec = embedding_service.get_embedding(question)

    # [2] Milvus 检索
    expr = f"subject == '{subject}'" if subject else None
    results = col.search(
        data=[query_vec],
        anns_field="embedding",
        param={"metric_type": "IP", "params": {"nprobe": 16}},
        limit=top_k,
        output_fields=["id", "parent_id", "child_text", "subject", "metadata"],
        expr=expr,
    )

    # [3] 去重取父块 ID
    parent_ids = list({hit.entity.get("parent_id") for hit in results[0]})
    parent_chunks = database.db.get_parent_chunks_by_ids(parent_ids)
    chunk_map = {c["id"]: c for c in parent_chunks}

    # [4] 组装结果
    output = []
    for hit in results[0]:
        pid = hit.entity.get("parent_id")
        if pid and pid in chunk_map:
            parent = chunk_map[pid]
            # 避免重复
            if any(o["parent_id"] == pid for o in output):
                continue
            output.append({
                "parent_id": pid,
                "subject": parent["subject_code"],
                "source": parent["source"],
                "content": parent["content"],
                "score": hit.distance,
            })

    return output


# ============ CLI ============

def main():
    parser = argparse.ArgumentParser(description="EduRAG 数据入库 / 查询工具")
    sub = parser.add_subparsers(dest="command")

    # init-collection
    sub.add_parser("init-collection", help="创建 Milvus Collection")

    # ingest
    p_ingest = sub.add_parser("ingest", help="扫描目录，分块入库")
    p_ingest.add_argument("--subject", default="ai", help="学科标签 (默认: ai)")
    p_ingest.add_argument("--data-dir", default=None, help="数据目录 (默认: 与 subject 对应的目录)")

    # query
    p_query = sub.add_parser("query", help="向量检索")
    p_query.add_argument("question", help="用户问题")
    p_query.add_argument("--subject", default=None, help="学科过滤")
    p_query.add_argument("--top-k", type=int, default=5, help="返回数量 (默认: 5)")

    args = parser.parse_args()

    if args.command == "init-collection":
        init_collection()

    elif args.command == "ingest":
        data_dir = args.data_dir
        if data_dir is None:
            # 默认路径: documents/data/{subject}_data
            data_dir = f"documents/data/{args.subject}_data"
        if not os.path.isdir(data_dir):
            logger.error("数据目录不存在: %s", data_dir)
            sys.exit(1)
        ingest(data_dir, subject=args.subject)

    elif args.command == "query":
        results = query(args.question, subject=args.subject, top_k=args.top_k)
        if not results:
            print("没有找到相关结果。")
            return
        print(f"\n找到 {len(results)} 条相关结果:\n")
        for i, r in enumerate(results, 1):
            print(f"[{i}] 学科: {r['subject']} | 来源: {r['source']} | 相似度: {r['score']:.4f}")
            print(f"    内容: {r['content'][:200]}...\n")

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
