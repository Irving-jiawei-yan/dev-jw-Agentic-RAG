from langchain_core.prompts import PromptTemplate
from langchain_community.llms.tongyi import Tongyi

client = Tongyi(model='qwen3.5-9b-gptq')
prompt = PromptTemplate.from_template("你是一个AI助手")

chain = prompt | client
print(type(chain))
res = chain.invoke()