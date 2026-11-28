"""
需求：实现一个天气查询的智能体
思路步骤：
1. 构建AgentCard
    1.1 构建AgentSkill
    1.2 构建AgentCard的其他信息
2. 构建A2AServer
    2.1 创建一个新的类，继承A2AServer
    2.2 实现初始化方法，调用父类的构造方法传入AgentCard
    2.3 实现handle_task方法，实现具体的业务逻辑
        2.3.1 初始化MCP的客户端
        2.3.2 直接调用天气工具
        2.3.3 封装Task
"""



# todo 1：导入依赖
# 说明：从 python_a2a 导入 A2A 核心组件
#       从 python_a2a.mcp 导入 MCPClient（用于调用 MCP 工具）
#       导入 asyncio 用于在同步方法中运行异步代码
from python_a2a import (
    A2AServer,
    run_server,
    AgentCard,
    AgentSkill,
    TaskStatus,
    TaskState
)
from python_a2a.mcp import MCPClient      # MCP 客户端，用于调用 MCP 工具
import asyncio                            # 用于在同步方法中运行异步代码


# todo 2：创建 AgentCard（代理名片）
# 说明：定义 WeatherServer 的元数据，用于 A2A 能力发现

# 1. 创建 AgentCard 实例
#    name="WeatherServer"：Agent 名称
#    description="用来查询天气"：Agent 功能描述
#    url="http://127.0.0.1:8005"：Agent 服务地址（A2A 端点）
#    skills=[AgentSkill(name="查询天气", description="查询指定城市的天气")]：技能列表
agent_card = AgentCard(
    name="WeatherServer",
    description="用来查询天气",
    url="http://127.0.0.1:8005",
    skills=[AgentSkill(name="查询天气", description="查询指定城市的天气")]
)


# todo 3：自定义 A2AServer 子类
# 说明：继承 A2AServer，在 __init__ 中初始化 MCPClient，
#       在 handle_task 中实现业务逻辑（调用 MCP 工具）

class WeatherServer(A2AServer):
    """
    天气查询 A2A 服务端
    组合 MCPClient，将 A2A 请求转换为 MCP 工具调用
    """

    def __init__(self):
        """
        构造函数
        1. 调用父类初始化，传入 AgentCard
        2. 创建 MCPClient 实例，指向 MCP Server 的地址
        """
        # 1. 初始化父类
        super().__init__(agent_card=agent_card)

        # 2. 创建 MCP 客户端，连接下游 MCP 服务
        #    MCP Server 在 mcp_weather_tool_agent.py 中启动，端口 6005
        self.mcp_client = MCPClient("http://127.0.0.1:6005")

    def handle_task(self, task):
        """
        处理 A2A 任务的核心方法（同步）

        参数：
            task（Task）：由 A2AServer 框架自动解析传入的 Task 对象

        返回：
            task（Task）：处理后的 Task 对象（包含更新的状态和 Artifacts）

        工作流程：
            ① 从 Task 中提取用户查询文本
            ② 判断是否包含"天气"关键字
            ③ 如果是，调用 MCP 工具查询天气
            ④ 将结果封装为 Artifacts
            ⑤ 更新状态为 COMPLETED
            ⑥ 返回 task
        """
        # 1. 打印收到的 Task（便于调试）
        print("收到A2A任务的task:=>", task)

        # 2. 从 Task 的 message 中提取查询文本
        #    安全访问：如果 task.message 不存在，返回空字典
        query = (task.message or {}).get("content", {}).get("text", "")
        print(f"[{self.agent_card.name} 日志] 收到 A2A 任务: '{query}'")

        # 3. 决策逻辑：判断是否包含"天气"
        if "天气" in query:
            # 3.1 提取城市（简化处理，实际可用正则或NER）
            city = "北京"  # 简单硬编码，实际可根据查询提取
            print(f"[{self.agent_card.name} 日志] 决策：任务需要天气数据，准备调用 MCP 工具...")

            # 3.2 异步调用 MCP 工具
            #    注意：call_tool 是异步方法，但 handle_task 是同步方法
            #    因此使用 asyncio.run() 在新的事件循环中执行
            try:
                # 调用 MCP 工具：工具名 "get_weather"，参数 city
                # asyncio.run() 会阻塞当前线程，直到异步调用完成
                weather_result = asyncio.run(
                    self.mcp_client.call_tool("get_weather", city=city)
                )
                print(f"[{self.agent_card.name} 日志] 从 MCP 工具获得结果: '{weather_result}'")

                # 3.3 将结果封装为 Artifacts
                task.artifacts = [
                    {"parts": [{"type": "text", "text": weather_result}]}
                ]

            except Exception as e:
                # 3.4 异常处理：如果 MCP 调用失败，返回错误信息
                error_msg = f"调用 MCP 工具失败: {e}"
                print(f"[{self.agent_card.name} 日志] {error_msg}")
                task.artifacts = [
                    {"parts": [{"type": "text", "text": error_msg}]}
                ]

        else:
            # 4. 如果查询不是天气相关，返回无法理解的消息
            task.artifacts = [
                {"parts": [{"type": "text", "text": "无法理解的任务"}]}
            ]

        # 5. 更新任务状态为 COMPLETED
        task.status = TaskStatus(state=TaskState.COMPLETED)

        # 6. 打印日志和返回结果
        print(f"[{self.agent_card.name} 日志] 任务完成，结果已返回给 A2A")
        print("task:=>", task)
        print("task.artifacts:=>", task.artifacts)

        return task


# todo 4：启动 A2A 服务
# 说明：创建 WeatherServer 实例，通过 run_server 启动 A2A HTTP 服务

if __name__ == "__main__":
    # 1. 实例化服务器
    server = WeatherServer()

    # 2. 打印启动信息
    print(f"[{server.agent_card.name}] 已启动，在 {server.agent_card.url}")

    # 3. 启动 A2A 服务
    #    参数说明：
    #       server：A2AServer 实例
    #       host="127.0.0.1"：监听地址（仅本机访问）
    #       port=8005：监听端口（与 AgentCard 中的 URL 端口一致）
    run_server(server, host="127.0.0.1", port=8005)


"""
================================================================================
补充说明：运行方式与常见问题
================================================================================
1. 运行前提（顺序很重要！）：
   Step 1: 启动 MCP Server（mcp_weather_tool_agent.py）
   Step 2: 启动本 A2A Server（当前文件）

   两者都启动后，A2A Server 才能成功调用 MCP 工具。

2. 运行命令：
   python -m agent_learn.A2A_base.a2a_mcp_collaboration.a2a_weather_agent

3. 预期输出（启动时）：
   [WeatherServer] 已启动，在 http://127.0.0.1:8005
   * Running on http://127.0.0.1:8005 (Press CTRL+C to quit)

   当收到 A2A 请求时，会打印：
   收到A2A任务的task:=> ...
   [WeatherServer 日志] 收到 A2A 任务: '查询北京天气'
   [WeatherServer 日志] 决策：任务需要天气数据，准备调用 MCP 工具...
   [WeatherServer 日志] 从 MCP 工具获得结果: '北京今天阳光明媚，29°C'
   [WeatherServer 日志] 任务完成，结果已返回给 A2A
   task:=> ...
   task.artifacts:=> ...

4. 测试客户端：
   可以使用 a2a_client_demo.py 发送请求，
   或使用 curl 模拟请求（需构造 A2A 协议格式）。

5. 常见问题：
   Q: 为什么要在同步方法中使用 asyncio.run()？
   A: handle_task 是同步方法（由 A2AServer 框架定义），
      而 MCPClient.call_tool 是异步方法（支持并发）。
      使用 asyncio.run() 是同步方法中调用异步代码的标准方式。

   Q: 如果 MCP Server 未启动，会怎样？
   A: asyncio.run() 会抛出连接异常（如 ConnectionRefusedError），
      然后被 except 捕获，返回错误信息给 A2A Client。

   Q: 如何改进城市提取逻辑？
   A: 可以使用正则表达式或调用 LLM 进行命名实体识别（NER），
      或使用专门的工具（如 spaCy）提取城市名称。

   Q: 可以同时调用多个 MCP 工具吗？
   A: 可以。只需创建多个 MCPClient 实例或复用同一个实例，
      在 handle_task 中依次调用即可。

6. 知识体系回顾（A2A + MCP 协作模式）：
    ┌─────────────────────────────────────────────────────────────┐
    │                  A2A + MCP 协作模式                         │
    ├─────────────────────────────────────────────────────────────┤
    │  A2A Server 作为“Agent 协作层”：                          │
    │    - 接收 A2A 请求（Task）                                 │
    │    - 决策并调用 MCP 工具（通过 MCPClient）                │
    │    - 将结果封装为 Artifacts 返回                          │
    │                                                          │
    │  MCP Server 作为“工具执行层”：                            │
    │    - 暴露具体工具（如 get_weather）                       │
    │    - 被 A2A Server 通过 MCP 协议调用                     │
    └─────────────────────────────────────────────────────────────┘

    这种分层设计使得系统具有极佳的灵活性和可扩展性：
        - 新增工具只需新增 MCP Server
        - 新增 Agent 只需新增 A2A Server
        - 两者通过标准协议通信，互不干扰

    这也是现代 AI Agent 系统的主流架构模式。
================================================================================
"""