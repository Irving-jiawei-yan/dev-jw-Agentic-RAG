"""
================================================================================
                    MCP 客户端实战（SSE 传输方式 / 直接调用）
================================================================================
1. 本节要做什么？
    编写一个 SSE 客户端，通过 HTTP 连接远程 MCP 服务端，直接调用其工具（get_weather）。
    与 stdio 客户端的区别：
        - stdio：客户端自动启动服务端子进程，通过标准输入输出通信
        - SSE：需手动启动服务端，客户端通过 HTTP 连接 SSE 端点进行通信

2. 运行前提
    必须先手动启动服务端（server_sse.py），确保服务端在监听。
    服务端启动后会显示：SSE端点: http://localhost:8001/sse

3. 核心关键点
    ① 连接方式：sse_client(url=server_url)
    ② 协议：使用 SSE（Server-Sent Events）进行通信
    ③ 工具调用：session.call_tool("工具名", arguments={...})

4. 与 stdio 客户端的代码差异
    | 对比维度       | stdio 客户端                    | SSE 客户端（本文件）            |
    |---------------|--------------------------------|--------------------------------|
    | 连接方式       | stdio_client(server_params)    | sse_client(url=server_url)     |
    | 服务端启动     | 自动启动子进程                   | 需手动提前启动                  |
    | 适用场景       | 本地开发/命令行工具              | 分布式、远程调用                |
================================================================================
"""


# todo 1：导入依赖
# 说明：引入异步 I/O、MCP 核心会话类、SSE 客户端、工具加载适配器
import asyncio
from mcp import ClientSession
from mcp.client.sse import sse_client   # SSE 传输方式的客户端
from langchain_mcp_adapters.tools import load_mcp_tools


# todo 2：配置服务端地址
# 说明：指向 SSE 服务端的 URL，需与服务端启动时的 host 和 port 一致
#       注意：使用 /sse 路径（FastMCP 默认端点）
server_url = "http://localhost:8080/sse"   # 服务端的 SSE 端点


# todo 3：全局变量（用于后续扩展）
mcp_client = None


# todo 4：异步主函数 run()
# 说明：通过 SSE 连接服务端，直接调用工具

async def run():
    global mcp_client

    # 1. 建立 SSE 连接
    #    sse_client(url) 返回两个流：(read_stream, write_stream)
    async with sse_client(url=server_url) as streams:
        # 2. 创建客户端会话，传入读写流
        async with ClientSession(*streams) as session:
            # 3. 握手初始化
            await session.initialize()

            # 4. 保存 session 到全局变量（便于外部访问）
            mcp_client = type("MCPClientHolder", (), {"session": session})()

            # 5. 自动发现服务端提供的所有工具（用于调试/查看）
            tools = await load_mcp_tools(session)
            # print(f"tools-->{tools}")

            # 6. 直接调用 get_weather 工具
            response = await session.call_tool("get_weather", arguments={})
            print(f"response-->{response}")   # 输出调用结果


# todo 5：程序入口
if __name__ == "__main__":
    asyncio.run(run())

