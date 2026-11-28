"""
=================================================================================
            A2A串行协作 -> Ticket Agent(票务代理服务器)
=================================================================================
"""


# todo 1：导入依赖
# 说明：从 python_a2a 导入 A2A 核心组件
#       A2AServer：核心服务器类，用于构建 A2A 服务端
#       run_server：启动服务器的函数
#       AgentCard：代理名片，描述 Agent 的元数据
#       AgentSkill：代理技能，描述 Agent 的具体能力
#       TaskStatus：任务状态对象
#       TaskState：任务状态枚举（SUBMITTED/COMPLETED/FAILED 等）
from python_a2a import (
    A2AServer,
    run_server,
    AgentCard,
    AgentSkill,
    TaskStatus,
    TaskState
)


# todo 2：创建 AgentCard（代理名片）
# 说明：AgentCard 是 Server Agent 的"身份证"，用于 A2A 能力发现
#       其他 Agent 通过 AgentCard 了解本 Agent 的能力和调用方式

# 1. 创建 AgentCard 实例
#    name="TicketAgentServer"：Agent 名称，用于标识
#    description="一个可以预订票务的专家 Agent。"：功能描述
#    url="http://127.0.0.1:5009"：服务地址（Client 通过此 URL 调用）
#    version="1.0.0"：版本号
#    skills=[AgentSkill(...)]：技能列表，描述具体能力
ticket_card = AgentCard(
    name="TicketAgentServer",
    description="一个可以预订票务的专家 Agent。",
    url="http://127.0.0.1:5009",
    version="1.0.0",
    skills=[
        AgentSkill(
            name="book_ticket",
            description="预订票务"
        )
    ]
)


# todo 3：自定义 A2AServer 子类
# 说明：继承 A2AServer，重写 handle_task 方法实现业务逻辑
#       本 Agent 专门处理票务预订请求，返回模拟预订结果

class TicketServer(A2AServer):
    """
    票务预订 A2A 服务端
    专门处理火车票预订请求，返回模拟预订结果
    后续可接入真实 MCP 工具或 API
    """

    def __init__(self):
        """
        构造函数：调用父类初始化，传入 AgentCard
        """
        super().__init__(agent_card=ticket_card)

    def handle_task(self, task):
        """
        处理 A2A 任务的核心方法

        参数：
            task（Task）：由 A2AServer 框架自动解析传入的 Task 对象

        返回：
            task（Task）：处理后的 Task 对象（包含更新的状态和 Artifacts）

        工作流程：
            ① 从 Task.message 中提取用户查询文本
            ② 判断是否同时包含"上海"和"北京"
            ③ 如果是，模拟预订成功并生成预订详情
            ④ 否则提示输入明确的出发地和目的地
            ⑤ 将结果封装为 Artifacts
            ⑥ 更新状态为 COMPLETED
            ⑦ 打印日志并返回 task
        """
        # 1. 打印收到的 Task（便于调试）
        print("收到A2A任务的task:=>", task)

        # 2. 从 Task 的 message 中提取查询文本
        query = (task.message or {}).get("content", {}).get("text", "")
        print(f"[{self.agent_card.name} 日志] 收到 A2A 任务: '{query}'")

        # 3. 决策逻辑：判断是否同时包含"上海"和"北京"
        if "上海" in query and "北京" in query:
            # 4. 模拟预订成功
            #    实际业务中，这里可替换为：
            #       - 调用 MCP 工具（如 mcp_ticket_agent.py）
            #       - 调用第三方票务 API（如 12306）
            #       - 查询票务数据库
            train_result = "上海到北京的火车票已经预订成功！  G1001,10车1A "
            print(f"[{self.agent_card.name} 日志] 预订成功: {train_result}")

        else:
            # 5. 如果缺少必要信息，返回提示
            train_result = "请输入明确的出发地和目的地。"
            print(f"[{self.agent_card.name} 日志] 缺少必要信息: {train_result}")

        # 6. 将结果封装为 Artifacts
        #    Artifacts 是 Task 的输出产物，会返回给 Client Agent
        task.artifacts = [
            {"parts": [{"type": "text", "text": train_result}]}
        ]

        # 7. 更新任务状态为 COMPLETED
        task.status = TaskStatus(state=TaskState.COMPLETED)

        # 8. 打印日志和返回结果
        print(f"[{self.agent_card.name} 日志] 任务处理完毕")
        print(f"[{self.agent_card.name} 日志] 输出结果task: {task}")
        print(f"[{self.agent_card.name} 日志] 输出结果task.artifacts: {task.artifacts}")

        return task


# todo 4：启动 A2A 服务
# 说明：创建 TicketServer 实例，通过 run_server 启动 A2A HTTP 服务

if __name__ == "__main__":
    # 1. 实例化服务器
    server = TicketServer()

    # 2. 打印启动信息
    print(f"[{server.agent_card.name}] 启动成功，服务地址: {server.agent_card.url}")

    # 3. 启动 A2A 服务
    #    参数说明：
    #       server：A2AServer 实例
    #       host="127.0.0.1"：监听地址（仅本机访问）
    #       port=5009：监听端口（与 AgentCard 中的 URL 端口一致）
    run_server(server, host="127.0.0.1", port=5009)


"""
================================================================================
补充说明：运行方式与常见问题
================================================================================
1. 运行命令：
   python -m agent_learn.A2A_base.a2a_serial.ticket_agent

2. 预期输出（启动时）：
   [TicketAgentServer] 启动成功，服务地址: http://127.0.0.1:5009
   * Running on http://127.0.0.1:5009 (Press CTRL+C to quit)

   当收到 A2A 请求时，会打印：
   收到A2A任务的task:=> ...
   [TicketAgentServer 日志] 收到 A2A 任务: '预订一张从北京到上海的火车票'
   [TicketAgentServer 日志] 预订成功: 上海到北京的火车票已经预订成功！G1001,10车1A
   [TicketAgentServer 日志] 任务处理完毕

3. 测试客户端：
   可以使用 A2AClient 发送请求：
   from python_a2a import A2AClient
   client = A2AClient("http://127.0.0.1:5009")
   result = client.ask("预订一张从北京到上海的火车票")
   print(result)   # 输出：上海到北京的火车票已经预订成功！G1001,10车1A

4. 常见问题：
   Q: 为什么只支持"上海"和"北京"两个城市？
   A: 本示例聚焦于 A2A 串行协作模式，使用简单关键词匹配演示流程。
      实际项目中可接入真实票务 API 支持任意城市。

   Q: 如何使票务预订更智能（支持日期、座位等）？
   A: 可以从 query 中提取更多信息（如日期、座位类型），
      或设计结构化输入格式（如 JSON）让 Client Agent 传递完整参数。

   Q: 这个 Agent 在串行协作中扮演什么角色？
   A: 它是串行链路的第二站，负责处理票务预订。
      可以与 Weather Agent 组合，先查天气再订票，形成完整的旅行规划服务。

   Q: 这个 Agent 可以独立使用吗？
   A: 可以！它是一个完整的 A2A 服务端，可以独立部署和调用。

5. 串行协作完整链路（Weather + Ticket）：
    ┌─────────────────────────────────────────────────────────────┐
    │              完整的串行协作链路（2 个 Agent）               │
    ├─────────────────────────────────────────────────────────────┤
    │  主控 Client                                               │
    │     ↓                                                      │
    │  ① WeatherAgentServer (端口 5008)                          │
    │     → 返回天气数据：{"温度": 30, "天气": "晴天"}           │
    │     ↓                                                      │
    │  ② TicketAgentServer (端口 5009)                           │
    │     → 返回订票结果："预订成功！G1001,10车1A"              │
    │     ↓                                                      │
    │  主控 Client 汇总结果，返回给用户                          │
    └─────────────────────────────────────────────────────────────┘

    实际项目中，主控 Agent 会依次调用这两个 Agent，
    将天气信息作为上下文传递给票务 Agent（例如根据天气推荐出行方式）。
================================================================================
"""