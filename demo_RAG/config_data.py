
md5_path = "./demo_RAG/data/md5/md5.text"


# Chroma
collection_name = "rag_db"
persist_directory = "./demo_RAG/data/chroma_db"


# spliter
chunk_size = 1000
chunk_overlap = 100
separators = ["\n\n", "\n", ".", "!", "?", "。", "！", "？", " ", ""]
max_split_char_number = 1000        # 文本分割的阈值

#
similarity_threshold = 1            # 检索返回匹配的文档数量

embedding_model_name = "bge-m3"
chat_model_name = "qwen3.5-9b-gptq"

session_config = {
        "configurable": {
            "session_id": "user_001",
        }
    }
