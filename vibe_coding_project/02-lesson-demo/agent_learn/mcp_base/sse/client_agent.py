"""
================================================================================
                    MCP 客户端实战（SSE 传输方式 / 直接调用）
================================================================================
1. 本脚本做什么? -> 业务场景
    通过SSE远程连接MCP服务端, 使用 LangChain Agent自动调用MCP工具.
    用户输入自然语言, Agent自动决策并调用对应的工具   get_weather / query_high_frequency_question...

2. 核心关键点
    1. 连接方式.                sse_client(url=server_url)
    2. Agent自动发现工具.        load_mcp_tools(session)
    3. 交互式循环.               用户输入 -> Agent决策 -> 工具调用 -> 返回结果
"""

# todo 1：导入依赖
# 说明：引入 JSON、异步 I/O、MCP 客户端、LangChain 组件等
import json
import asyncio
from langchain_openai import ChatOpenAI
from mcp import ClientSession
from mcp.client.sse import sse_client               # SSE 传输方式的客户端
from langchain_mcp_adapters.tools import load_mcp_tools
from langchain.agents import create_tool_calling_agent, AgentExecutor
from langchain_core.prompts import ChatPromptTemplate
from agent_learn.config import Config


# todo 2：初始化配置和模型
# 说明：从 config.py 读取 API 配置，创建 LLM 实例
conf = Config()

llm = ChatOpenAI(
    base_url=conf.base_url,
    api_key=conf.api_key,
    model=conf.model_name,
    temperature=0.1
)


# todo 3：配置服务端地址
# 说明：指向 SSE 服务端的 URL，需与服务端启动时的 host 和 port 一致
server_url = "http://localhost:8080/sse"


# todo 4：全局变量
mcp_client = None


# todo 5：异步主函数 run_agent()
# 说明：通过 SSE 连接服务端 → 加载工具 → 创建 Agent → 交互循环

async def run_agent():
    global mcp_client

    # 1. 建立 SSE 连接
    async with sse_client(url=server_url) as streams:
        # 2. 创建客户端会话
        async with ClientSession(*streams) as session:
            # 3. 握手初始化
            await session.initialize()

            # 4. 保存 session 到全局变量
            mcp_client = type("MCPClientHolder", (), {"session": session})()

            # 5. 自动发现服务端提供的所有工具
            tools = await load_mcp_tools(session)

            # 6. 创建 Prompt 模板
            prompt_template = ChatPromptTemplate.from_messages([
                ("system", "你是一个乐于助人的助手，能够调用工具回答用户问题。"),
                ("human", "{input}"),
                ("placeholder", "{agent_scratchpad}"),
            ])

            # 7. 创建工具调用型 Agent
            agent = create_tool_calling_agent(llm, tools, prompt_template)

            # 8. 创建 Agent 执行器
            agent_executor = AgentExecutor(
                agent=agent,
                tools=tools,
                verbose=True          # 打印详细执行日志，便于调试
            )

            # 9. 交互循环
            print("MCP客户端启动，输入'quit'退出")
            while True:
                query = input("\nQuery: ").strip()
                if query.lower() == "quit":
                    break

                try:
                    response = await agent_executor.ainvoke({"input": query})
                    print(f"response-->{response}")
                except Exception:
                    print("解析有问题")


# todo 6：程序入口
if __name__ == "__main__":
    asyncio.run(run_agent())

