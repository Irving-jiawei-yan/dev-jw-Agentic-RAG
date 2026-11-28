__import__('pysqlite3')
import sys
sys.modules['sqlite3'] = sys.modules.pop('pysqlite3')
from langchain_chroma import Chroma
import config_data as config


class VectorStoreService(object):
    _insttance = None
    _vector_store = None

    def __new__(cls,*args, **kwargs):
        if cls._insttance is None:
            cls._insttance = super(VectorStoreService,cls).__new__(cls)
        return cls._insttance
    def __init__(self, embedding):
        """
        :param embedding: 嵌入模型的传入
        """
        if self._vector_store is None:
            self.embedding = embedding
            self._vector_store = Chroma(
                collection_name=config.collection_name,
                embedding_function=self.embedding,
                persist_directory=config.persist_directory,
            )
        self.vector_store = self._vector_store

    def get_retriever(self):
        """返回向量检索器，方便加入chain"""
        return self.vector_store.as_retriever(search_kwargs={"k": config.similarity_threshold})


if __name__ == '__main__':
    from langchain_openai.embeddings import OpenAIEmbeddings
    base_embedding = OpenAIEmbeddings(
    model="bge-m3",
    openai_api_base="http://host.docker.internal:8007/v1", # vllm服务地址
    openai_api_key="dummy-key", # vllm不需要真实key，随便填
)
    retriever = VectorStoreService(base_embedding).get_retriever()

    res = retriever.invoke("我的体重180斤，尺码推荐")
    # print(res)
    count = 0
    for i in res:
        count += 1
        print(count)
        print(i.page_content)
