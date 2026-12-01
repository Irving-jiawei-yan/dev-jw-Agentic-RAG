# from langchain_openai import ChatOpenAI
# from python_a2a import run_server,AIAgentRouter,AgentNetwork
# from python_a2a.langchain import to_a2a_server
# import asyncio
# from demo_muti_agent.config import Config


# conf = Config()

# async def main():
#     # 创建LangChain LLM
#     llm = ChatOpenAI(base_url=conf.chatmodel_base_url,
#                      api_key=conf.api_key,
#                      model=conf.chatmodel,
#                      temperature=0.1,
#                      streaming=True)
    # 转换为A2A服务器
    # llm_server = to_a2a_server(llm)  # 已淘汰

    # print(llm_server.agent_card)
    # # 启动服务器
    # run_server(llm_server, port=5555)

# if __name__ == "__main__":
#     asyncio.run(main())





# 这种也不行，penAIA2AServer 这个封装，它的服务路由不是 /a2a/tasks/send，TicketAgent、WeatherAgent 是继承 A2AServer，SDK 给它们注册标准 A2A 路径：
# POST /a2a/tasks/send   
# A2AClient 标准行为：{base}/a2a/tasks/send
# OpenAIA2AServer 暴露的接口：{base}/tasks/send


# from demo_muti_agent.config import Config
# conf = Config()

# import os
# os.environ["OPENAI_BASE_URL"] = conf.chatmodel_base_url

# from python_a2a import OpenAIA2AServer, run_server


# system_prompt = """
# 你是A2A路由决策Agent。只输出置信度高的Agent
# 可选Agent只有两个：
# - WeatherAgent：负责天气查询、气温、天气预报相关请求
# - TicketAgent：负责火车票、机票预订、票务查询相关请求

# 规则：
# 1. 严格只输出JSON，不能有任何额外文字、解释、markdown、注释；
# 2. agent_name 只能是 "WeatherAgent"、"TicketAgent" 或者 null；
# 3. confidence 是 0~1 的小数：意图明确给高分，拿不准、不属于上面两类，confidence给0；
# 4. 如果用户问题不属于这两个Agent的能力范围，或者你无法判断，agent_name设为 null，confidence=0；
# 输出格式固定：{"agent_name": "xxx", "confidence": 0.xx}
# """

# # 兼容你现在的 conf.chatmodel_base_url，支持本地vLLM、Ollama、通义千问等OpenAI兼容接口
# router_agent = OpenAIA2AServer(
#     base_url=conf.chatmodel_base_url,
#     api_key=conf.api_key,
#     model=conf.chatmodel,
#     system_prompt=system_prompt,
#     temperature=0.1
# )

# if __name__ == "__main__":
#     run_server(router_agent, port=5555)


from demo_muti_agent.config import Config
from langchain_openai import ChatOpenAI
from python_a2a import A2AServer, run_server, AgentCard, AgentSkill, TaskStatus, TaskState

conf = Config()
print(conf.chatmodel)
# 直接实例化，可控，不受环境变量影响
llm_client = ChatOpenAI(base_url=conf.chatmodel_base_url,
                    api_key=conf.api_key,
                    model=conf.chatmodel,
                    temperature=0.1)

system_prompt = """
你是A2A路由决策Agent。
可选Agent只有两个：
- WeatherAgent：负责天气、气温、温度、下雨、预报、阴晴、风力、湿度这类和天气气象相关请求。只要句子里出现【天气】关键词，优先匹配WeatherAgent。
- TicketAgent：负责火车票、机票、航班、车次、订票、退票、改签、票价、出发到达这类票务相关请求；**仅出现“查+城市”，没有机票/火车/航班等票务词，不能判定为TicketAgent**。


打分规则：
1. confidence 只判断【用户意图是否匹配Agent职责】，不用关心子Agent能不能成功执行任务；
2. 关键词清晰、意图明确匹配 → confidence 0.8 ~ 0.95；
3. 意图间接、没有明确关键词但语义明显匹配 → confidence 0.5 ~ 0.7；
4. 语义模糊、很难判定归属 → confidence 0.3 ~ 0.4；
5. 完全不属于两类业务、无法判断 → agent_name: null，confidence: 0；

输出约束：
1. 严格只输出JSON，不能有任何额外文字、解释、markdown、注释；
2. agent_name 只能是 "WeatherAgent"、"TicketAgent" 或者 null；
输出格式固定：{"agent_name": "xxx", "confidence": 0.xx}

禁止优先选择列表靠前的Agent，严格根据用户语义匹配，不要受列表顺序影响！
"""

router_card = AgentCard(
    name="RouterAgent",
    description="路由决策Agent",
    url="http://127.0.0.1:5555",
    skills=[AgentSkill(name="route", description="路由用户请求")]
)

class RouterA2AServer(A2AServer):
    def __init__(self):
        super().__init__(agent_card=router_card)
        self.llm = llm_client
        self.sp = system_prompt

    def handle_task(self, task):
        try:
            query = task.message["content"]["text"]
            resp = self.llm.invoke([
                {"role":"system", "content":self.sp},
                {"role":"user", "content":query}
            ])
            print("="*50)
            print("【发给LLM完整messages 原始对象】")
            print(resp)
            print("="*50)
            raw_text = resp.content.strip()
            # 简单清洗：去掉 ```json 标记，防止json解析失败
            if raw_text.startswith("```json"):
                raw_text = raw_text.removeprefix("```json").removesuffix("```").strip()
            task.artifacts = [{"parts":[{"type":"text","text":raw_text}]}]
            task.status = TaskStatus(state=TaskState.COMPLETED)
        except Exception as e:
            # 重点：LLM报错时，依然返回成功状态，不返回500，阻止SDK重试探测
            print(f"[Router LLM ERROR] {e}")
            fallback_json = '{"agent_name": null, "confidence": 0}'
            task.artifacts = [{"parts": [{"type": "text", "text": fallback_json}]}]
            task.status = TaskStatus(state=TaskState.COMPLETED)
        return task

if __name__ == "__main__":
    srv = RouterA2AServer()
    run_server(srv, port=5555)





