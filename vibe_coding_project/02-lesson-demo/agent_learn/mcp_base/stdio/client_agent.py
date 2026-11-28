"""
===========================================================================================
                           MCP客户端实战 -> StdIO 传输方式 Agent调用
===========================================================================================
1. 该脚本要做什么? -> 业务场景.
    编写1个MCP客户端, 自动启动服务端(server_stdio.py)
    通过 LangChain的Agent机制 调用MCP工具(天气查询 + 高频问题查询)
    用于可以再命令行中输入自然语言, Agent自动决策并调用对应的MCP工具.

2. 对比 "直接调用"版本的区别, 即:  client_raw.py  和 client_agent.py 的区别
   <<<对比维度>>>       <<<直接调用(client_raw.py)>>>        <<<Agent调用(client_agent.py)>>>
    调用方式            手动指定工具名 call_tool()             Agent根据用户输入自动选择工具
    LLM参与               无                               有(大模型决策调用哪个工具)
    交互方式              代码固定调用                       命令行交互循环, 用户自由输入
    适用场景             测试工具是否正常                     集成到智能体工作流中

3. 核心特点
    1. 不需要手动先启动服务端.
    2. 通过 Agent 实现自然语言 -> 工具调用的自动转换.
    3. 支持多轮对话交互 -> while True 死循环

4. 数据流推演 -> 一次完整的 Agent 调用
    1. 用户输入: "北京天气怎么样?"
        ↓
    2. Agent 接收输入, LLM分析意图
        ↓
    3. 决策: 调用 get_weather() 工具
        ↓
    4. 通过 MCP协议调用服务端 get_weather()
        ↓
    5. 服务端返回: "北京的天气是多云"
        ↓
    6. Agent 将结果整理成自然语言返回给用户.
        ↓

5. 关键依赖.
    langchain_mcp_adapters          提供 MCP 与 LangChain的适配
    create_tool_calling_agent       创建工具调用型 Agent
    AgentExecutor                   Agent的执行器, 管理运行循环.
"""

# todo 1：导入依赖
# 说明：引入必要的库和模块，包括路径处理、异步 I/O、MCP 适配器、LangChain 组件
import os
import sys
# 将项目根目录添加到 Python 路径，方便导入 config 等模块
sys.path.append(os.path.join(os.path.dirname(__file__), "../../.."))

import asyncio
from langchain_mcp_adapters.tools import load_mcp_tools
from langchain_openai import ChatOpenAI
from langchain.agents import create_tool_calling_agent, AgentExecutor
from langchain_core.prompts import ChatPromptTemplate
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from agent_learn.config import Config


# todo 2：初始化配置和模型
# 说明：从 config.py 读取 API 配置，创建 LLM 实例

conf = Config()

# 1. 创建 LLM 实例
#    temperature=0.1 保证回答的确定性，减少随机性
llm = ChatOpenAI(
    base_url=conf.base_url,
    api_key=conf.api_key,
    model=conf.model_name,
    temperature=0.1
)


# todo 3：配置 MCP 服务端
# 说明：指定要启动的服务端脚本，配置子进程启动参数

# 1. 服务端脚本路径（相对于运行目录）
server_script = r"./server_stdio.py"

# 2. 配置服务端启动参数
#    command：根据文件扩展名选择 python 或 node
#    args：脚本路径作为参数传递
server_params = StdioServerParameters(
    command="python" if server_script.endswith(".py") else "node",
    args=[server_script],
)

# 3. 全局变量，用于存储 MCP 会话
mcp_client = None


# todo 4：定义异步主函数 run_agent()
# 说明：启动服务端 → 建立连接 → 加载工具 → 创建 Agent → 交互循环

async def run_agent():
    """异步主函数：启动 MCP 服务端并运行 Agent 交互循环"""
    global mcp_client

    # 1. 启动服务端子进程，通过 stdio 建立双向通信
    async with stdio_client(server_params) as (read, write):
        # 2. 创建客户端会话，管理请求与响应
        async with ClientSession(read, write) as session:
            # 3. 握手初始化，告知服务端"客户端已就绪"
            await session.initialize()

            # 4. 将 session 存入全局变量，便于外部访问
            mcp_client = type("MCPClientHolder", (), {"session": session})()

            # 5. 自动发现服务端注册的所有工具
            #    返回工具对象列表，可直接用于 LangChain Agent
            tools = await load_mcp_tools(session)

            # 6. 创建 Prompt 模板
            #    - system：系统角色设定
            #    - human：用户输入占位符
            #    - placeholder：Agent 中间步骤占位符（ReAct 循环用）
            prompt_template = ChatPromptTemplate.from_messages([
                ("system", "你是一个乐于助人的助手，能够调用工具回答用户问题。"),
                ("human", "{input}"),
                ("placeholder", "{agent_scratchpad}"),
            ])

            # 7. 创建工具调用型 Agent
            #    create_tool_calling_agent：标准工具调用 Agent 创建函数
            agent = create_tool_calling_agent(llm, tools, prompt_template)

            # 8. 创建 Agent 执行器
            #    - agent：Agent 实例
            #    - tools：可用工具列表
            #    - verbose=True：打印详细执行日志，便于调试
            agent_executor = AgentExecutor(
                agent=agent,
                tools=tools,
                verbose=True
            )

            # 9. 交互循环
            print("MCP客户端启动，输入'quit'退出")
            while True:
                # 接收用户输入
                query = input("\nQuery: ").strip()

                # 退出条件
                if query.lower() == "quit":
                    break

                # 调用 Agent 执行
                try:
                    response = await agent_executor.ainvoke({"input": query})
                    print(f"response-->{response}")
                except Exception as e:
                    print(f"解析有问题: {e}")


# todo 5：程序入口
# 说明：使用 asyncio.run() 运行异步主函数
if __name__ == "__main__":
    asyncio.run(run_agent())
