"""
===================================================================
        A2A + MCP 协作实战 -> MCP 服务器
===================================================================
1. 当前脚本要做什么?
    需求: 启动1个MCP服务, 实现天气相关的工具.
    创建1个独立的MCP服务端, 它通过MCP协议暴漏 "天气查询" 工具.
    这个MCP Server将作为 A2A服务端的 底层工具提供者.

2. 思路步骤
    1. 创建1个FastMCP对象.
    2. 创建和注册工具.
        2.1 实现天气查询的逻辑.
        2.2 实现装饰器对于工具的描述.
    3. 启动FastMCP
        3.1 转成 fastapi-app
        3.2 使用uvicorn启动

"""

# todo 1：导入依赖
# 说明：从 python_a2a.mcp 导入 FastMCP 和 create_fastapi_app
#       注意：这是 python_a2a 包中的 MCP 实现，与原始 mcp 包不同
import uvicorn
from python_a2a.mcp import FastMCP, create_fastapi_app


# todo 2：创建 MCP 服务实例
# 说明：使用 FastMCP 创建 MCP 服务端，该服务端将暴露工具供 A2A Server 调用

# 1. 创建 MCP 实例
#    参数 name="WeatherTool"：服务名称，用于标识此 MCP 服务
mcp = FastMCP(name="WeatherTool")


# todo 3：定义 MCP 工具
# 说明：使用 @mcp.tool 装饰器将函数注册为 MCP 工具
#       此工具可被 A2A Server 通过 MCP Client 调用

# 1. 定义工具函数
#    参数：
#       name="get_weather"：工具名称（唯一标识）
#       description="获取城市天气"：工具描述（帮助 LLM/Agent 理解用途）
@mcp.tool(name="get_weather", description="获取城市天气")
def get_weather(city: str) -> str:
    """
    获取指定城市的天气信息（模拟实现）

    参数：
        city (str)：城市名称（如 "北京"）

    返回：
        str：天气描述字符串
    """
    # 打印日志，便于调试
    print(f"[MCP 工具 Agent 日志] 收到工具调用，查询城市: {city}")

    # 模拟天气数据（实际项目可替换为真实 API 调用）
    if city == "北京":
        return "北京今天阳光明媚，29°C"

    # 其他城市返回提示信息
    return f"找不到 {city} 的天气"


# todo 4：启动 MCP 服务
# 说明：将 MCP 实例包装为 FastAPI 应用，通过 Uvicorn 启动 HTTP 服务

if __name__ == "__main__":
    # 1. 创建 FastAPI 应用
    #    create_fastapi_app(mcp) 自动生成 MCP 协议的 HTTP 端点
    app = create_fastapi_app(mcp)

    # 2. 打印启动信息
    print("[MCP 工具 Agent] 已启动，在 http://127.0.0.1:6005")

    # 3. 启动 Uvicorn 服务
    #    host="127.0.0.1"：仅本机访问
    #    port=6005：监听端口（确保未被占用）
    uvicorn.run(app, host="127.0.0.1", port=6005)


"""
================================================================================
补充说明：运行方式与常见问题
================================================================================
4. 常见问题：
   Q: 这个 MCP Server 和原始的 mcp 包有什么区别？
   A: 原始 mcp 包使用 from mcp.server.fastmcp import FastMCP，
      本文件使用 from python_a2a.mcp import FastMCP（A2A 生态集成版）。

   Q: 为什么要用 python_a2a.mcp 而不是 mcp 包？
   A: python_a2a.mcp 与 A2A 生态集成更紧密，
      便于后续在 A2A Server 的 handle_task 中通过 MCP Client 调用。

   Q: 端口 6005 可以修改吗？
   A: 可以，修改 uvicorn.run() 中的 port 参数即可。

   Q: 这个 MCP Server 如何被 A2A Server 调用？
   A: 后续的 A2A Server 中会使用 MCP Client 连接到此服务的 URL，
      然后调用 get_weather 工具。详见下一个文件。

5. 与课程整体的衔接：
   本文件是 A2A + MCP 协作的第一部分（MCP 工具层）。
   第二部分是 A2A 服务端（结合 MCP Client），
   第三部分是 A2A 客户端（发送请求）。

   通过这三个组件的组合，可以构建一个完整的、分布式的 AI Agent 系统。
================================================================================
"""