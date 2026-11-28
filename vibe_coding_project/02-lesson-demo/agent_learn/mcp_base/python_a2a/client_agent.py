"""
===========================================================================================
                           MCP服务端实战 -> python_a2a包 + FastAPI

1. 本小节做什么?
    使用 python_a2a包的MCPClient 连接服务端, 将MCP工具转为 LangChain工具.
    通过Agent实现自然语言交互, 用户输入问题, Agent自动决策并调用对应的工具

2. 与 "直接调用" 版本的区别, 即:  client_raw  Vs client_agent
    <<<对比维度>>>          <<直接调用 -> client_raw.py)        Agent调用
    调用方式                    手动 call_tool()                Agent根据用户输入自动选择工具.
    LLM参与                     无                             有, 大模型决策调用哪个工具
    交互方式                    代码固定调用                      命令行交互循环, 用户自由输入
    工具转换                    直接调用                          需要 to_langchain_tool() 转换

3. 核心关键点
    1. MCPClient:               python_a2a 提供的统一客户端, 管理连接 和 会话.
    2. to_langchain_tool():     将MCP工具转换成 LangChain可识别的工具模式.
    3. Agent交互:               用户输入 -> Agent决策 -> 工具调用 -> 返回结果.
===========================================================================================
"""



# todo 1：导入依赖
import asyncio
import json
import logging
from langchain.agents import create_tool_calling_agent, AgentExecutor
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from python_a2a.mcp import MCPClient
from python_a2a.langchain import to_langchain_tool      # 关键：将 MCP 工具转为 LangChain 工具
from agent_learn.config import Config


# todo 2：初始化配置和模型
conf = Config()

# 1. 创建 LLM 实例，temperature=0.1 保证回答确定性
llm = ChatOpenAI(
    base_url=conf.base_url,
    api_key=conf.api_key,
    model=conf.model_name,
    temperature=0.1
)


# todo 3：配置日志
# 说明：INFO 级别可看到调用关键信息
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# todo 4：异步主函数 test_mcp_tools()
# 说明：连接服务端 → 获取工具 → 转换为 LangChain 格式 → 创建 Agent → 交互循环

async def test_mcp_tools():
    # 1. 创建 MCP 客户端，指向服务端地址（端口 8010）
    client = MCPClient("http://localhost:8010")

    try:
        # 2. 获取服务端提供的所有工具列表
        tools = await client.get_tools()
        logger.info("可用工具列表：")
        for tool in tools:
            print(tool)
            logger.info(f"- {tool.get('name', '未知')}: {tool.get('description', '无描述')}")

        # 3. 【关键步骤】将 MCP 工具转换为 LangChain 工具
        #    to_langchain_tool(server_url, tool_name) 返回 LangChain 可识别的工具对象
        get_weather_tool = to_langchain_tool("http://localhost:8010", "get_weather")
        query_high_frequency_question = to_langchain_tool("http://localhost:8010", "query_high_frequency_question")
        tools = [get_weather_tool, query_high_frequency_question]

        # 4. 创建 Prompt 模板
        prompt_template = ChatPromptTemplate.from_messages([
            ("system", "你是一个乐于助人的助手，能够调用工具回答用户问题。工具不需要传参。"),
            ("human", "{input}"),
            ("placeholder", "{agent_scratchpad}"),
        ])

        # 5. 创建工具调用型 Agent
        agent = create_tool_calling_agent(llm, tools, prompt_template)

        # 6. 创建 Agent 执行器
        agent_executor = AgentExecutor(
            agent=agent,
            tools=tools,
            verbose=True          # 打印详细执行日志
        )

        # 7. 交互循环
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

    except Exception as e:
        logger.error(f"MCP 客户端出错：{str(e)}", exc_info=True)
    finally:
        # 8. 关闭客户端连接，释放资源
        await client.close()


# todo 5：主函数
async def main():
    await test_mcp_tools()


# todo 6：程序入口
if __name__ == "__main__":
    asyncio.run(main())


