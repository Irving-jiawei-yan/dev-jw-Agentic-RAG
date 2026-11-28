# import numpy as np
# from langchain_openai import OpenAIEmbeddings

# base_embedding = OpenAIEmbeddings(
#     model="bge-m3",
#     openai_api_base="http://host.docker.internal:8007/v1",
#     openai_api_key="dummy-key",
# )

# # 测试向量
# q_vec = base_embedding.embed_query("如何减肥")
# doc_relevant_vec = base_embedding.embed_query("减肥就是要少吃多练")
# doc_irrelevant_vec = base_embedding.embed_query("多肉植物耐旱，浇水遵循干透浇透的原则")

# def cosine_sim(v1, v2):
#     v1, v2 = np.array(v1), np.array(v2)
#     norm1, norm2 = np.linalg.norm(v1), np.linalg.norm(v2)
#     if norm1 == 0 or norm2 == 0: return 0.0
#     return np.dot(v1, v2) / (norm1 * norm2)

# sim_relevant = cosine_sim(q_vec, doc_relevant_vec)
# sim_irrelevant = cosine_sim(q_vec, doc_irrelevant_vec)

# print(f"相关相似度: {sim_relevant:.4f}")   # 预期 > 0.7
# print(f"无关相似度: {sim_irrelevant:.4f}") # 预期 < 0.3

# if sim_relevant > sim_irrelevant and sim_relevant > 0.6:
#     print("✅ Pooling 正确，embedding 质量良好")
# else:
#     print("❌ Pooling 可能仍有问题")




import numpy as np
from langchain_openai import OpenAIEmbeddings

base_embedding = OpenAIEmbeddings(
    model="bge-m3",
    openai_api_base="http://host.docker.internal:8007/v1",
    openai_api_key="dummy-key",
)

def embed_query_bge(text: str):
    # bge-m3 query前缀
    return base_embedding.embed_query(f"query: {text}")

def embed_doc_bge(text: str):
    # bge-m3 passage前缀
    return base_embedding.embed_query(f"passage: {text}")

# 测试向量
q_vec = embed_query_bge("如何减肥")
doc_relevant_vec = embed_doc_bge("减肥就是要少吃多练")
doc_irrelevant_vec = embed_doc_bge("多肉植物耐旱，浇水遵循干透浇透的原则")

def cosine_sim(v1, v2):
    v1, v2 = np.array(v1), np.array(v2)
    norm1, norm2 = np.linalg.norm(v1), np.linalg.norm(v2)
    if norm1 == 0 or norm2 == 0: return 0.0
    return np.dot(v1, v2) / (norm1 * norm2)

sim_relevant = cosine_sim(q_vec, doc_relevant_vec)
sim_irrelevant = cosine_sim(q_vec, doc_irrelevant_vec)

print(f"相关相似度: {sim_relevant:.4f}")
print(f"无关相似度: {sim_irrelevant:.4f}")

if sim_relevant > sim_irrelevant and sim_relevant > 0.6:
    print("✅ Pooling 正确，embedding 质量良好")
else:
    print("❌ Pooling 仍有问题")