"""
=================================================================================
            A2A串行协作 -> Weather Agent(天气代理服务器)
=================================================================================
1. 当前脚本要做什么?
    创建1个独立的A2A天气代理服务器, 监听5008, 专门处理天气查询请求, 返回模拟天气数据.
    这是A2A串行协作案例的第1个Agent, 后续会与其它Agent串联协作.

2. A2A串行协作架构概览
    串行协作: 多个Agent按顺序依次处理任务. 每个AgentCard完成自己的工作后将结果传递给下一个Agent.

    用户请求 -> Agent A(天气查询) -> Agent B(旅游推荐)
                 ↓                     ↓
               返回天气数据            结合天气推荐行程

3. 与之前的 A2A Server的区别
    <<对比维度>>                <<A2A + MCP协作>>             <<A2A串行>>
    数据来源                通过MCP Client调用外部工具          内部模拟数据(简化版)
    协作模式                A2A + MCP分层协作                  A2A串行协作(Agent间串联)
    复杂度                 较高(涉及2个协议)                    较低(纯A2A)
    定位                   展示完整的企业级架构                  展示Agent间串行协作模式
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
#    name="WeatherAgentServer"：Agent 名称，用于标识
#    description="一个天气预报查询的专家 Agent"：功能描述
#    url="http://127.0.0.1:5008"：服务地址（Client 通过此 URL 调用）
#    skills=[AgentSkill(...)]：技能列表，描述具体能力
agent_card = AgentCard(
    name="WeatherAgentServer",
    description="一个天气预报查询的专家 Agent",
    url="http://127.0.0.1:5008",
    skills=[
        AgentSkill(
            name="query",
            description="接受天气查询",
            examples=["天气北京"]     # 示例帮助其他 Agent 理解调用方式
        )
    ]
)


# todo 3：自定义 A2AServer 子类
# 说明：继承 A2AServer，重写 handle_task 方法实现业务逻辑
#       本 Agent 专门处理天气查询请求，返回模拟天气数据

class WeatherAgentServer(A2AServer):
    """
    天气查询 A2A 服务端
    专门处理天气查询请求，返回模拟天气数据
    后续可接入真实 MCP 工具或 API
    """

    def __init__(self):
        """
        构造函数：调用父类初始化，传入 AgentCard
        """
        super().__init__(agent_card=agent_card)

    def handle_task(self, task):
        """
        处理 A2A 任务的核心方法

        参数：
            task（Task）：由 A2AServer 框架自动解析传入的 Task 对象

        返回：
            task（Task）：处理后的 Task 对象（包含更新的状态和 Artifacts）

        工作流程：
            ① 从 Task.message 中提取用户查询文本
            ② 判断是否包含"天气"关键字
            ③ 如果是，生成模拟天气数据
            ④ 将结果封装为 Artifacts
            ⑤ 更新状态为 COMPLETED
            ⑥ 打印日志并返回 task
        """
        # 1. 打印收到的 Task（便于调试）
        print("收到A2A任务的task:=>", task)

        # 2. 从 Task 的 message 中提取查询文本
        #    安全访问：如果 task.message 不存在，返回空字典
        query = (task.message or {}).get("content", {}).get("text", "")
        print(f"[{self.agent_card.name} 日志] 收到 A2A 任务: '{query}'")

        # 3. 决策逻辑：判断是否包含"天气"
        if "天气" in query:
            print(f"[{self.agent_card.name} 日志] 决策：任务需要天气数据，准备调用工具...")

            try:
                # 4. 生成模拟天气数据
                #    实际业务中，这里可替换为：
                #       - 调用 MCP 工具（如 mcp_weather_tool_agent.py）
                #       - 调用第三方天气 API（如和风天气、OpenWeatherMap）
                #       - 查询天气数据库
                weather_result = {"温度": 30, "天气": "晴天"}
                print(f"[{self.agent_card.name} 日志] 获得天气结果: '{weather_result}'")

                # 5. 将结果封装为 Artifacts
                #    Artifacts 是 Task 的输出产物，会返回给 Client Agent
                task.artifacts = [
                    {"parts": [{"type": "text", "text": weather_result}]}
                ]

            except Exception as e:
                # 6. 异常处理：如果调用失败，返回错误信息
                error_msg = f"调用工具失败: {e}"
                print(f"[{self.agent_card.name} 日志] {error_msg}")
                task.artifacts = [
                    {"parts": [{"type": "text", "text": error_msg}]}
                ]

        else:
            # 7. 如果查询不是天气相关，返回"无法理解"消息
            task.artifacts = [
                {"parts": [{"type": "text", "text": "无法理解的任务"}]}
            ]

        # 8. 更新任务状态为 COMPLETED
        task.status = TaskStatus(state=TaskState.COMPLETED)

        # 9. 打印日志和返回结果
        print(f"[{self.agent_card.name} 日志] 任务处理完毕")
        print(f"[{self.agent_card.name} 日志] 输出结果task: {task}")
        print(f"[{self.agent_card.name} 日志] 输出结果task.artifacts: {task.artifacts}")

        return task


# todo 4：启动 A2A 服务
# 说明：创建 WeatherAgentServer 实例，通过 run_server 启动 A2A HTTP 服务

if __name__ == "__main__":
    # 1. 实例化服务器
    server = WeatherAgentServer()

    # 2. 打印启动信息
    print(f"[{server.agent_card.name}] 已启动，在 {server.agent_card.url}")

    # 3. 启动 A2A 服务
    #    参数说明：
    #       server：A2AServer 实例
    #       host="127.0.0.1"：监听地址（仅本机访问）
    #       port=5008：监听端口（与 AgentCard 中的 URL 端口一致）
    run_server(server, host="127.0.0.1", port=5008)


"""
================================================================================
补充说明：运行方式与常见问题
================================================================================
1. 运行命令：
   python -m agent_learn.A2A_base.a2a_serial.weather_agent

2. 预期输出（启动时）：
   [WeatherAgentServer] 已启动，在 http://127.0.0.1:5008
   * Running on http://127.0.0.1:5008 (Press CTRL+C to quit)

   当收到 A2A 请求时，会打印：
   收到A2A任务的task:=> ...
   [WeatherAgentServer 日志] 收到 A2A 任务: '查询北京天气'
   [WeatherAgentServer 日志] 决策：任务需要天气数据，准备调用工具...
   [WeatherAgentServer 日志] 获得天气结果: '{"温度": 30, "天气": "晴天"}'
   [WeatherAgentServer 日志] 任务处理完毕

3. 测试客户端：
   可以使用 A2AClient 发送请求：
   from python_a2a import A2AClient
   client = A2AClient("http://127.0.0.1:5008")
   result = client.ask("天气北京")
   print(result)   # 输出：{"温度": 30, "天气": "晴天"}

4. 常见问题：
   Q: 为什么使用模拟数据而不是真实天气 API？
   A: 本示例聚焦于 A2A 串行协作模式，模拟数据简化了演示。
      实际项目中可替换为真实 API 或 MCP 工具调用。

   Q: 如何使天气查询更智能（支持多城市）？
   A: 可以从 query 中提取城市名称（如使用正则或 LLM），
      然后根据城市返回不同天气数据。

   Q: 这个 Agent 在串行协作中扮演什么角色？
   A: 它是串行链路的第一站，负责获取天气数据。
      后续会有其他 Agent（如旅游推荐 Agent）接收天气结果并继续处理。

   Q: 这个 Agent 可以独立使用吗？
   A: 可以！它是一个完整的 A2A 服务端，可以独立部署和调用，
      也可以作为串行协作链路的一部分与其他 Agent 配合使用。

5. 知识体系回顾（A2A 串行协作 vs 分层协作）：
    ┌─────────────────────────────────────────────────────────────┐
    │                  A2A 协作模式对比                           │
    ├─────────────────────────────────────────────────────────────┤
    │  分层协作（A2A + MCP）：                                   │
    │     A2A Server ←→ MCP Server（工具层）                    │
    │     特点：纵向分层，A2A 负责协作，MCP 负责工具执行        │
    │                                                          │
    │  串行协作（A2A + A2A）：                                  │
    │     Agent A → Agent B → Agent C（业务层）                │
    │     特点：横向串联，多个 Agent 按顺序处理同一任务         │
    └─────────────────────────────────────────────────────────────┘

    本文件是串行协作的基石，后续会看到多个 Agent 串联工作。
================================================================================
"""