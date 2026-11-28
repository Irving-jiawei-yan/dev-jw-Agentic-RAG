# 内置向量存储的使用
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_openai import OpenAIEmbeddings
from langchain_community.document_loaders.csv_loader import CSVLoader


# 对接本地vllm的bge-m3 embedding服务
embedding_mdoel = OpenAIEmbeddings(
    model="bge-m3",
    openai_api_base="http://host.docker.internal:8007/v1", # vllm服务地址
    openai_api_key="dummy-key", # vllm不需要真实key，随便填
)
# vector_store = InMemoryVectorStore(embedding=embedding_mdoel)

# # 文档加载
# loader = CSVLoader(file_path="demo_prompt_engineer/data/info.csv",
#                    encoding="utf-8",
#                    source_column='source')
# documents = list(loader.lazy_load())
# # print(documents)

# # 添加文档到向量存储，并指定id
# vector_store.add_documents(documents=documents, ids=[f'idx{str(i)}' for i in range(1,len(documents)+1)])
# # 删除文档（通过指定的id删除）
# vector_store.delete(ids=["id1"])
# # 相似性搜索
# similar_docs = vector_store.similarity_search("学python有用吗？", 4)
# print(similar_docs)
# print(len(similar_docs))
# for doc in similar_docs:
#     print(doc.page_content)




# # 外部（Chroma）向量存储的使用
from langchain_chroma import Chroma

vector_store = Chroma(
    collection_name="example_test",
    embedding_function=embedding_mdoel,
    persist_directory="demo_prompt_engineer/chroma_db",  # Where to save data locally, remove if not necessary
)

# 文档加载
loader = CSVLoader(file_path="demo_prompt_engineer/data/info.csv",
                   encoding="utf-8",
                   source_column='source')
documents = list(loader.lazy_load())
# print(documents)

# 添加文档到向量存储，并指定id
vector_store.add_documents(documents=documents, ids=[f'idx{str(i)}' for i in range(1,len(documents)+1)])
# 删除文档（通过指定的id删除）
vector_store.delete(ids=["id1"])
# 相似性搜索
similar_docs = vector_store.similarity_search("学python有用吗？", 4)
print(similar_docs)
print(len(similar_docs))
for doc in similar_docs:
    print(doc.page_content)
