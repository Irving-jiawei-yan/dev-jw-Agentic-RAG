"""
===========================================================================================
                           MCP客户端实战 -> StdIO 传输方式 直接调用
===========================================================================================
1. 该脚本要做什么? -> 业务场景.
    我们要编写1个MCP客户端, 连接上一节启动的MCP服务端(server_stdio.py)
    然后调用 服务端 暴漏的两个工具:
        1. get_weather -> 查询天气.
        2. query_high_frequency_question -> 查询高频问题.
    本脚本重点展示"直接调用"方式, 客户端代码直接发起工具调用, 不经过 Agent.


2. 核心特点 -> 客户端会自动启动服务端
    1. 不需要手动先启动服务端.
        客户端代码运行时会自动启动 server_stdio.py 作为子进程.
        所有直接运行客户端即可, 无需提前打开服务端.

    2. 自动工具发现.
        通过 load_mcp_tools(session) 可以自动获取服务端注册的所有工具.
        就像"服务员拿出菜单, 让你看看今天有什么菜"


3. 核心概念
    1. StdioServerParameters
        配置如何启动MCP服务端子进程, 参数如下:
        - command: 启动命令 python / node
        - args: 脚本路径 或者 参数列表

    2. stdio_client(server_params)
        异步上下文管理器, 通过 stdio 简历与服务端的连接.
        返回两个流: read_stream, write_stream

    3. ClientSession
        管理MCP通信会话, 负责发送请求 和 接收响应.
        -- initialize()  握手初始化, 告诉服务端"我准备好通信了"
        -- call_tool(name, arguments) 调用指定工具

    4. load_mcp_tools(session)
        自动从服务端获取所有工具的定义列表.
        返回1个工具对象列表, 每个工具包含 name, description, parameters 等信息.

    5. async await
        全异步编程模式, 避免阻塞主进程, 提高并发性能.


4. 数据流推演 -> 一次完整的客户端调用.
    1. 客户端启动, 自动通过 stdio 拉起 server_stdio.py 子进程
        ↓
        ↓
    2. 客户端与服务端建立双向通信通道(read / write)
        ↓
        ↓
    3. 客户端创建 ClientSession, 调用 initialize() 完成握手
        ↓
        ↓
    4. load_mcp_tools(session) -> 自动获取服务端工具列表
        ↓
        ↓
    5. 客户端调用 session.call_tool("get_weather", arguments={})
        ↓
        ↓
    6. 服务端执行 get_weather() 函数, 返回: "北京的天气是多云"
        ↓
        ↓
    7. 客户端打印结果.

记忆(理解):
    MCP客户端就像'万能遥控器', 连上服务端就能调用任何工具.
    而 load_mcp_tools 就像'自动搜台', 帮你找到所有可用的功能.
"""

# todo 1：导入依赖
# 说明：引入异步 I/O 库、MCP 工具适配器、MCP 核心类和 stdio 客户端
import asyncio
from langchain_mcp_adapters.tools import load_mcp_tools
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


# todo 2：配置 MCP 服务端脚本路径
# 说明：告诉客户端要启动哪个 Python 脚本作为 MCP 服务端
# 1. 使用正斜杠相对路径，避免 Windows 反斜杠转义问题
server_script = "./server_stdio.py"     # 如果是Mac本报错就写成 'server_stdio.py' 或者写绝对路径.


# todo 3：配置 MCP 服务端启动参数
# 说明：StdioServerParameters 定义了如何启动服务端子进程
server_params = StdioServerParameters(
    command="python",
    args=[server_script],
)


# todo 4：定义全局变量（用于后续可能的扩展）
mcp_client = None


# todo 5：主要的异步函数 run()
async def run():
    global mcp_client

    # 启动 MCP 服务端子进程，通过 stdio 建立连接
    async with stdio_client(server_params) as (read, write):
        # 创建客户端会话
        async with ClientSession(read, write) as session:
            # 握手初始化
            await session.initialize()

            # 保存 session 到全局变量
            mcp_client = type("MCPClientHolder", (), {"session": session})()

            # 自动发现工具
            tools = await load_mcp_tools(session)
            print(f"tools-->{tools}")

            # 调用 get_weather 工具
            response = await session.call_tool("get_weather", arguments={})
            print(f"response-->{response}")


# todo 6：程序入口
if __name__ == "__main__":
    asyncio.run(run())