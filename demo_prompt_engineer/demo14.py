# 内置向量存储的使用
from langchain_openai import OpenAIEmbeddings
from langchain_community.document_loaders.csv_loader import CSVLoader
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatMessagePromptTemplate
from langchain_core.vectorstores import InMemoryVectorStore

chat_model = ChatOpenAI(model='qwen3.5-9b-gptq',
                    base_url = "http://host.docker.internal:8001/v1",
                    api_key='123',
                    extra_body={"chat_template_kwargs": {"enable_thinking": False} } # 禁用思考过程
                    )

from langchain_core.embeddings import Embeddings
import numpy as np

# 对bge-m3模型的输出做L2归一化
class L2NormalizedEmbeddings(Embeddings):
    def __init__(self, base_embeddings: OpenAIEmbeddings):
        self.base_embeddings = base_embeddings

    def embed_documents(self, texts):
        embeddings = self.base_embeddings.embed_documents(texts)
        return self._normalize(embeddings)

    def embed_query(self, text):
        embedding = self.base_embeddings.embed_query(text)
        return self._normalize([embedding])[0]

    def _normalize(self, embeddings):
        arr = np.array(embeddings)
        norms = np.linalg.norm(arr, axis=1, keepdims=True)
        norms[norms == 0] = 1  # 防止除以0
        return (arr / norms).tolist()

# 对接本地vllm的bge-m3 embedding服务
base_embedding = OpenAIEmbeddings(
    model="bge-m3",
    openai_api_base="http://host.docker.internal:8007/v1", # vllm服务地址
    openai_api_key="dummy-key", # vllm不需要真实key，随便填
)

# 检验embedding模型输出的模长
output  = base_embedding.embed_query("如何减肥")
ourput_np = np.array(output)
norm2 = np.linalg.norm(ourput_np)
print(norm2)


# embedding_model = L2NormalizedEmbeddings(base_embedding)
# # 检索向量库
# vector_store = InMemoryVectorStore(embedding=embedding_model)
# input_text = "如何减肥"

# vector_store.add_texts([
#     "杭州西湖的苏堤春天开满桃花，风景十分优美",
#     "减肥就是要少吃多练",
#     "Python中的列表是可变序列，可以随时增删元素",
#     "在减脂期间吃东西很重要,清淡少油控制卡路里摄入并运动起来",
#     "龙井茶属于绿茶，冲泡水温建议80到85摄氏度",
#     "跑步是很好的运动哦",
#     "春天适合播种向日葵，保证充足光照更容易开花",
#     "减脂不要极端节食，容易代谢下降、反弹",
#     "唐诗《春晓》的作者是孟浩然",
#     "蛋白质可以增强饱腹感，减脂期优先吃鸡蛋、鱼虾、瘦肉、豆制品",
#     "Docker容器可以把应用和依赖打包，方便部署迁移",
#     "力量训练可以增加肌肉量，肌肉越多基础代谢越高",
#     "猫咪每天大概需要睡12到16个小时",
#     "每天保证充足饮水，多喝水有助于代谢，餐前喝水可以减少食量",
#     "钱塘江大潮一般在农历八月十五前后最为壮观",
#     "睡眠不足会升高饥饿激素，更容易想吃高热量食物",
#     "RAG检索增强生成可以利用外部知识库补充大模型信息",
#     "减脂可以吃粗粮替代精米白面，比如玉米、燕麦、红薯",
#     "多肉植物耐旱，浇水遵循干透浇透的原则",
#     "跳绳燃脂效率很高，适合没时间出门跑步的人",
#     "古筝是中国传统弹拨乐器，共有21根琴弦",
#     "减脂期不是不能吃碳水，而是要选对碳水、控制总量",
#     "长江是我国第一长河",
#     "体重短期波动很正常，不要因为一天体重上涨就焦虑",
#     "Flask是轻量级的Python Web开发框架",
#     "有氧搭配力量训练，减脂效果会比只做有氧更好",
#     "桂花可以用来制作桂花糕、桂花茶",
#     "奶茶、蛋糕、油炸食品热量密度很高，减脂期尽量少吃",
#     "大雁每年秋天会向南迁徙过冬",
#     "减脂速度不宜过快，每周减重0.5~1kg是比较健康的范围",
#     "银杏是古老的孑遗植物，秋天叶片会变成金黄色",
#     "HIIT高强度间歇训练耗时短，燃脂后还存在持续后燃效应",
#     "律诗一般分为八句，分为首联、颔联、颈联、尾联",
#     "减脂期酒精热量高，而且会优先代谢酒精阻碍脂肪燃烧",
#     "路由器的作用是实现不同网络之间的数据转发",
#     "蔬菜热量低、膳食纤维丰富，减脂餐可以大量搭配绿叶菜",
#     "锦鲤的适宜水温大约在20~25摄氏度",
#     "空腹有氧适合部分人群，但低血糖人群不建议空腹长时间运动",
#     "宣纸产自安徽泾县，常用于国画和书法创作",
#     "减脂记录体重建议每周固定时间称一次，不要一天多次称重"
# ])
# result = vector_store.similarity_search(input_text, k=5)
# # print(result)
# for i in result:
#     print(i.page_content)

# result_with_scores = vector_store.similarity_search_with_score(input_text, k=5)
# print("\n=== 调试：召回分数 ===")
# for doc, score in result_with_scores:
#     # 注意：如果是余弦相似度，分数越接近 1 越相似；如果是 L2 距离，分数越接近 0 越相似
#     print(f"分数: {score:.4f} | 内容: {doc.page_content[:30]}...") 


# reference_text = "["
# for doc in result:
#     reference_text += doc.page_content
# reference_text += "]"

# chain = prompt | print_prompt | model | StrOutputParser()
# res = chain.invoke({"input": input_text, "context": reference_text})
# print(res)
 