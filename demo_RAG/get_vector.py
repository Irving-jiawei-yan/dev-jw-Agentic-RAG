# from langchain_community.document_loaders import UnstructuredFileLoader
# from langchain.text_splitter import RecursiveCharacterTextSplitter
# from langchain_community.embeddings import HuggingFaceEmbeddings
# from langchain_community.vectorstores import FAISS  # 向量数据库
from langchain_community.document_loaders import UnstructuredFileLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.embeddings import HuggingFaceBgeEmbeddings
from langchain_community.vectorstores import FAISS
import requests
from langchain_core.embeddings import Embeddings
from typing import List,Optional

# ====================== 【自定义 VLLM BGE-M3 Embedding】 ======================
class VLLMEmbedding(Embeddings):
    def __init__(self, api_url: str, api_key: str = "empty"):
        """
        :param api_url: VLLM 服务地址, 例如 http://192.168.1.100:8000/v1
        """
        self.api_url = api_url
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """批量文本向量化（给文档用）"""
        return self._get_embeddings(texts)

    def embed_query(self, text: str) -> List[float]:
        """单条文本向量化（给用户查询用）"""
        return self._get_embeddings([text])[0]

    def _get_embeddings(self, texts: List[str]) -> List[List[float]]:
        """调用 VLLM API 获取向量"""
        # 清理空文本（避免报错）
        texts = [t.replace("\n", " ").strip() for t in texts]
        
        data = {
            "model": "bge-m3",        # 你VLLM里启动的模型名
            "input": texts,
            "encoding_format": "float"
        }

        try:
            response = requests.post(
                f"{self.api_url}/embeddings",
                headers=self.headers,
                json=data,
                timeout=60
            )
            response.raise_for_status()
            res = response.json()

            # 按 OpenAI / VLLM 标准格式解析向量
            return [d["embedding"] for d in res["data"]]

        except Exception as e:
            print(f"VLLM Embedding API 调用失败: {e}")
            raise





def main():
    # 定义向量模型路径
    EMBEDDING_MODEL = './m3e-base'

    # 第一步：加载文档：
    loader = UnstructuredFileLoader('物流信息.txt')
    data = loader.load()
    print(f'data-->{data}')
    # 第二步：切分文档：
    text_split = RecursiveCharacterTextSplitter(chunk_size=128,
                                                chunk_overlap=4)
    split_data = text_split.split_documents(data)
    print(f'split_data-->{split_data}')

    # 第三步：初始化huggingface模型embedding
    # embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
    embeddings = VLLMEmbedding(
    api_url="http://host.docker.internal:8007/v1"   # Docker Desktop 访问物理机固定地址
)
    print(embeddings)

    # 第四步：将切分后的文档进行向量化，并且存储下来
    db = FAISS.from_documents(split_data, embeddings)
    db.save_local('/opt/yjw/demo_RAG/faiss/camp')

    return split_data


if __name__ == '__main__':
    split_data = main()
    print(f'split_data-->{split_data}')

