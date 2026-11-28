"""
================================================================================
                    A2A + MCP 协作实战 - A2A 客户端
================================================================================
1. 本节要做什么？
    创建一个 A2A 客户端，通过 A2A 协议向 WeatherServer（A2A Agent）发送请求，
    最终由 MCP Server 执行天气查询并返回结果。

    这是 A2A + MCP 协作链路的“用户侧入口”——User 通过客户端发起请求，
    经过 A2A Server → MCP Client → MCP Server 的完整链路，最终拿到天气结果。

2. A2A + MCP 协作架构（客户端在其中的位置）
    ┌─────────────────────────────────────────────────────────────────┐
    │                  完整协作链路（已完结）                        │
    ├─────────────────────────────────────────────────────────────────┤
    │  User → A2AClient (本文件) → A2A Server (a2a_weather_agent)  │
    │                    ↓                                          │
    │       A2A Server 内部 → MCPClient → MCP Server               │
    │                    ↓                                          │
    │       MCP Server 返回天气结果 → MCPClient → A2A Server       │
    │                    ↓                                          │
    │       A2A Server 封装 Artifacts → A2AClient → User          │
    └─────────────────────────────────────────────────────────────────┘

    整个协作链路完整闭环：
        - MCP Server：提供天气工具（工具层）
        - A2A Server：Agent 协作层（业务决策 + 调用 MCP 工具）
        - A2A Client：用户交互层（发起请求，展示结果）

3. 与之前 A2AClient 的区别
    | 对比维度       | 基础 A2AClient（之前）         | 本文件（A2A + MCP 协作）       |
    |---------------|-------------------------------|---------------------------------|
    | 服务端目标     | 简单的 A2A Server（模拟数据）   | A2A Server + MCP Server 的组合  |
    | 数据来源       | 服务端内部硬编码               | 服务端通过 MCP 获取实时数据     |
    | 实际意义       | 演示 A2A 通信基础              | 演示真实业务场景的协作架构      |

4. 代码执行流程（完整）
    ① 用户运行本脚本（main_client.py）
    ② 创建 A2AClient，指向 WeatherServer（http://127.0.0.1:8005）
    ③ 调用 agent_client.ask(query)
    ④ A2AClient 构建 A2A 协议请求（Task），发送给 WeatherServer
    ⑤ WeatherServer.handle_task() 被调用
    ⑥ WeatherServer 决策：需要天气 → 调用 MCPClient
    ⑦ MCPClient 调用 MCP Server（http://127.0.0.1:6005）的 get_weather 工具
    ⑧ MCP Server 返回天气结果
    ⑨ WeatherServer 将结果封装为 Artifacts，更新 Task 状态
    ⑩ A2AClient 收到响应，解析并打印结果

5. 运行前提
    - MCP Server（mcp_weather_tool_agent.py）必须先启动（端口 6005）
    - A2A Server（a2a_weather_agent.py）必须先启动（端口 8005）
    - 然后运行本客户端

6. 注意事项
    - 客户端使用 asyncio.run()，因为需要支持异步
    - A2AClient.ask() 方法本身是同步的，但这里为了与整体异步风格保持一致使用 asyncio
    - 如果任何服务未启动，客户端会报连接错误

================================================================================
"""


# todo 1：导入依赖
# 说明：导入 asyncio 用于异步主函数，导入 A2AClient 用于与 A2A Server 通信
import asyncio
from python_a2a import A2AClient


# todo 2：异步主函数
# 说明：创建 A2AClient 实例，发送请求并打印结果
async def main():
    """
    异步主函数
    流程：
        ① 创建 A2AClient，指向 A2A Server 地址
        ② 打印日志
        ③ 调用 ask() 发送查询
        ④ 打印结果
    """
    # 1. 创建 A2AClient 实例
    #    参数传入 WeatherServer 的 URL（运行在 8005 端口）
    agent_client = A2AClient("http://127.0.0.1:8005")

    # 2. 打印启动日志
    print("[主客户端日志] 准备向天气 Agent 发送任务...")

    # 3. 发起 A2A 调用
    #    ask() 方法是同步的，但我们在异步函数中调用，它会阻塞当前协程
    #    查询内容明确请求北京的天气
    query = "请帮我查一下北京的天气"
    result = agent_client.ask(query)

    # 4. 打印最终结果
    print(f"[主客户端日志] 收到最终结果: '{result}'")


# todo 3：程序入口
# 说明：使用 asyncio.run() 运行异步主函数
if __name__ == "__main__":
    # 提醒用户确保相关服务已启动
    print("请确保 mcp_weather_tool_agent.py 和 a2a_weather_agent.py 正在运行...")
    print("=" * 60)

    # 运行主函数
    asyncio.run(main())


"""
================================================================================
补充说明：运行方式与常见问题
================================================================================
1. 运行前提（顺序很重要！）：
   Step 1: 启动 MCP Server（mcp_weather_tool_agent.py）
   Step 2: 启动 A2A Server（a2a_weather_agent.py）
   Step 3: 运行本客户端（main_client.py）

2. 运行命令：
   python -m agent_learn.A2A_base.a2a_mcp_collaboration.main_client

3. 预期输出：
   ============================================================
   请确保 mcp_weather_tool_agent.py 和 a2a_weather_agent.py 正在运行...
   ============================================================
   [主客户端日志] 准备向天气 Agent 发送任务...
   [主客户端日志] 收到最终结果: '北京今天阳光明媚，29°C'

4. 常见问题：
   Q: 如果 A2A Server 未启动，会怎样？
   A: 会抛出 ConnectionRefusedError，客户端会崩溃。
      实际项目中应添加异常处理。

   Q: ask() 是同步方法，为什么放在异步函数中？
   A: 虽然 ask() 是同步的，但将它放在异步函数中便于未来扩展（如并发请求多个 Agent）。
      如果不使用异步，可以直接用同步方式调用。

   Q: 如果要查询其他城市的天气，如何修改？
   A: 修改 query 变量中的城市名称（注意 MCP Server 目前只支持"北京"，其他城市返回提示）。

   Q: 为什么客户端的打印结果包含了服务端的完整链路日志？
   A: 服务端设置了 verbose 日志，打印了每个步骤，方便调试。
      生产环境可关闭 verbose 或使用日志级别控制。

5. 知识体系回顾（A2A + MCP 协作完整案例总结）：
    ┌─────────────────────────────────────────────────────────────┐
    │         A2A + MCP 协作完整案例（共 3 个文件）              │
    ├─────────────────────────────────────────────────────────────┤
    │  文件1: mcp_weather_tool_agent.py                          │
    │         → MCP Server，提供天气查询工具                     │
    │                                                          │
    │  文件2: a2a_weather_agent.py                              │
    │         → A2A Server，接收 A2A 请求，调用 MCP 工具       │
    │                                                          │
    │  文件3: main_client.py（本文件）                          │
    │         → A2A Client，发起请求，展示最终结果             │
    └─────────────────────────────────────────────────────────────┘

    这个案例展示了如何将 A2A 协议和 MCP 协议组合使用：
        - A2A 负责 Agent 之间的协作（Client ↔ Server）
        - MCP 负责 Agent 与工具之间的标准化调用（Server ↔ Tool）

    这种分层架构使得系统具有以下优势：
        - 可扩展性：新增 Agent 只需实现 A2AServer，新增工具只需实现 MCP Server
        - 关注点分离：Agent 协作逻辑与工具实现逻辑解耦
        - 可复用性：MCP Server 可被多个 A2A Server 共享调用
        - 标准化：两种协议都是开放标准，便于与其他系统集成

================================================================================
"""