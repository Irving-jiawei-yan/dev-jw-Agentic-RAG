from langchain_core.prompts import PromptTemplate
from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import StrOutputParser

parse = StrOutputParser()
model = ChatOpenAI(model='qwen3.5-9b-gptq',
                    base_url = "http://host.docker.internal:8001/v1",
                    api_key='123',
                    model_kwargs={"chat_template_kwargs": {"enable_thinking": False}  # 禁用思考过程
    })

prompt1 = PromptTemplate.from_template(
    "我邻居姓：{lastname}, 刚生了{gender}，请起名，仅告知名字无需其它内容"
)

prompt2 = PromptTemplate.from_template(
    "请优化这个名字，使其更有诗意：{name}"
)

chain = prompt1 | model 
# chain = prompt1 | model | parse | prompt2 | model | parse
res = chain.invoke({"lastname": "张", "gender": "女儿"})
print(res.content) 
print(type(res)) 