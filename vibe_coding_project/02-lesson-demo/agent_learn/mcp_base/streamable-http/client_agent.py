"""
===========================================================================================
                           MCP 客户端实战 -> Streamable-HTTP / Agent调用 传输方式
===========================================================================================
1. 该脚本要做什么? -> 业务场景.
    通过Streamable-HTTP连接远程MCP服务端, 使用 LangChain Agent自动调用MCP工具.
    用户输入自然语言, Agent自动决策并调用对应的工具, 例如: 天气查询、高频问题查询.

2. 与 直接调用 版本的对比.
    <<<对比维度>>>          <<直接调用(client_raw.py)>>>             <<Agent调用(当前文件)>>>
      调用方式                  手动 call_tool()                      Agent根据用户输入, 自动选择工具
      LLM参与                   无                                   有, 大模型决策调用哪个工具
      交互方式                  代码固定调用                           命令行交互循环, 用户自由输入.


3. 与 SSE版本的区别, 即: SSE  vs Streamable.
    <<<对比维度>>>          <<SSE(已弃用)>>>                <<Streamable>>>
     导入模块               mcp.client.sse.sse_client       mcp.client.streamable_http.streamablehttp_client
     端点路径               /sse                            /mcp
     标准状态               Deprecated                      当前推荐

"""



# todo 1：导入依赖
import json
import logging
import asyncio
from langchain_openai import ChatOpenAI
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client      # Streamable-HTTP 客户端
from langchain_mcp_adapters.tools import load_mcp_tools
from langchain.agents import create_tool_calling_agent, AgentExecutor
from langchain_core.prompts import ChatPromptTemplate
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


# todo 3：配置服务端地址
# 说明：Streamable-HTTP 端点路径为 /mcp，与 SSE 的 /sse 不同
server_url = "http://127.0.0.1:8001/mcp"


# todo 4：配置日志
# 说明：DEBUG 级别便于调试，生产环境建议改为 INFO
logging.basicConfig(
    level=logging.INFO,
    format='[客户端] %(asctime)s - %(levelname)s - %(message)s'
)

# todo 5：全局变量（用于后续扩展）
mcp_client = None


# todo 6：异步主函数 run_agent()
# 说明：连接服务端 → 初始化会话 → 加载工具 → 创建 Agent → 交互循环

async def run_agent():
    global mcp_client

    logging.info(f"准备连接到 Streamable-HTTP 服务器: {server_url}")

    # 1. 建立 Streamable-HTTP 连接
    #    streamablehttp_client 返回三个值：(read_stream, write_stream, _)
    async with streamablehttp_client(server_url) as (read, write, _):
        logging.info("连接已成功建立！")

        # 2. 创建客户端会话
        async with ClientSession(read, write) as session:
            # 3. 握手初始化
            await session.initialize()
            logging.info("会话初始化成功，可以开始加载工具。")

            # 4. 保存 session 到全局变量
            mcp_client = type("MCPClientHolder", (), {"session": session})()

            # 5. 自动发现服务端提供的所有工具
            tools = await load_mcp_tools(session)

            # 6. 创建 Prompt 模板
            prompt = ChatPromptTemplate.from_messages([
                ("system", "你是一个乐于助人的助手，能够调用工具回答用户问题。"),
                ("human", "{input}"),
                ("placeholder", "{agent_scratchpad}"),
            ])

            # 7. 创建工具调用型 Agent
            agent = create_tool_calling_agent(llm, tools, prompt)

            # 8. 创建 Agent 执行器
            agent_executor = AgentExecutor(
                agent=agent,
                tools=tools,
                verbose=True          # 打印详细执行日志
            )

            # 9. 交互循环
            print("MCP客户端启动，输入'quit'退出")
            while True:
                query = input("\nQuery: ").strip()
                if query.lower() == "quit":
                    break

                logging.info(f"处理用户查询: {query}")
                try:
                    response = await agent_executor.ainvoke({"input": query})
                    print(f"response-->{response}")
                except Exception:
                    print("解析有问题")


# todo 7：程序入口
if __name__ == "__main__":
    try:
        asyncio.run(run_agent())
    except Exception as e:
        logging.error(f"客户端运行失败: {e}", exc_info=True)

