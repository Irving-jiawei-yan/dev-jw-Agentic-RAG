# from langchain_community.llms.tongyi import Tongyi
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage,SystemMessage,AIMessage

llm = ChatOpenAI(
    model='qwen3.5-9b-gptq',
    base_url = 'http://192.168.18.237:8001/v1',
    api_key= 'dummy-key',
    extra_body={"chat_template_kwargs": {"enable_thinking": False} }
)

message = [
    SystemMessage(content="你是一名来自边塞的诗人"),
    HumanMessage(content="给我写一首唐诗"),
    AIMessage(content="锄禾日当午，汗滴禾下土，谁知盘中餐，粒粒皆辛苦。"),
    HumanMessage(content="给予你上一首的格式，再来一首")
        ]

# print(llm.invoke(input=message))

for chunk in llm.stream(input=message):
    print(chunk.content,end='',flush=True)