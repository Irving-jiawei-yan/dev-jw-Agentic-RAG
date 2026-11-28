

# todo 1：导入依赖
# 说明：导入 A2A 协议的核心基类和运行函数，以及任务状态管理模块
from python_a2a import A2AServer, run_server, AgentCard, AgentSkill, TaskStatus, TaskState


# todo 2：创建 AgentCard（服务名片）
# 说明：定义该 Agent 的身份信息、服务地址和技能列表。
#       这是 A2A 协议服务发现的基础数据，主控协调器通过它来识别该 Agent 的能力。
agent_card = AgentCard(
    name="WeatherAgentServer",
    description="一个天气预报查询的专家 Agent",
    url="http://127.0.0.1:5008",
    skills=[
        AgentSkill(
            name="query",
            description="接受天气查询查询",
            examples=["天气北京"]   # 示例输入，帮助路由层进行意图匹配
        )
    ]
)


# todo 3：定义天气 Agent 服务器类
# 说明：继承 A2AServer，通过重写 handle_task 方法实现自定义业务逻辑。
#       这种写法相比 to_a2a_server 更“底层”，但赋予了开发者对任务处理的完全控制权。
class WeatherAgentServer(A2AServer):
    def __init__(self):
        # 将上一步定义的名片传入父类，完成服务注册
        super().__init__(agent_card=agent_card)

    # todo 4：重写 handle_task 核心逻辑
    # 说明：这是 A2A 服务器的“心脏”函数。
    #       输入：A2A Task 对象（包含用户消息、上下文等）
    #       输出：处理完毕的 Task 对象（包含结果 Artifacts 和最终状态）
    def handle_task(self, task):
        # 4.1 请求解析（防御性编程）
        #     从嵌套的字典结构中安全提取用户输入的文本。
        #     使用层层 .get() 防止因字段缺失导致程序崩溃。
        print("收到A2A任务的task:=>", task)
        query = (task.message or {}).get("content", {}).get("text", "")
        print(f"[{self.agent_card.name} 日志] 收到 A2A 任务: '{query}'")

        # 4.2 业务决策与工具调用
        #     决策逻辑：如果查询包含“天气”，则模拟调用 MCP 工具获取数据。
        #     注：此处将“MCP工具调用”简化为直接构造字典，在实际项目中，
        #     这里可以是 requests.get() 调用第三方 API，或者是数据库查询。
        if "天气" in query:
            print(f"[{self.agent_card.name} 日志] 决策：任务需要天气数据，准备调用工具...")
            try:
                # 模拟从 MCP 模块获得的结果（真实场景下可替换为实际工具调用）
                weather_result = {"温度": 30, "天气": "晴天"}
                print(f"[{self.agent_card.name} 日志] 从 MCP 工具获得结果: '{weather_result}'")

                # 4.3 封装输出（Artifacts）
                #     将结果保存为 task.artifacts。
                #     注意规范：artifacts 必须是一个列表，内部包含 parts 列表。
                #     这种设计支持多模态返回（如同时返回文本和图片）。
                task.artifacts = [{"parts": [{"type": "text", "text": weather_result}]}]
            except Exception as e:
                # 4.4 异常处理（优雅降级）
                #     即使工具调用失败，也要返回错误信息并标记完成，避免客户端死等。
                error_msg = f"调用 工具失败: {e}"
                print(f"[{self.agent_card.name} 日志] {error_msg}")
                task.artifacts = [{"parts": [{"type": "text", "text": error_msg}]}]
        else:
            # 如果关键词不匹配，返回提示信息
            task.artifacts = [{"parts": [{"type": "text", "text": "无法理解的任务"}]}]

        # 4.5 更新任务状态
        #     必须显式将状态设置为 COMPLETED，否则调用方会认为任务仍在执行中。
        task.status = TaskStatus(state=TaskState.COMPLETED)

        # 4.6 日志输出（便于调试）
        #     带 Agent 名前缀的日志是 A2A 分布式调试的关键手段。
        print(f"[{self.agent_card.name} 日志] 任务处理完毕")
        print(f"[{self.agent_card.name} 日志] 输出结果task: {task}")
        print(f"[{self.agent_card.name} 日志] 输出结果task.artifacts: {task.artifacts}")
        return task


# todo 5：程序入口
# 说明：实例化服务器并运行，绑定到 127.0.0.1:5008。
#       该服务将阻塞主线程，持续监听 A2A 请求。
if __name__ == "__main__":
    server = WeatherAgentServer()
    print(f"[{server.agent_card.name}] 已启动，在 {server.agent_card.url}")
    run_server(server, host="127.0.0.1", port=5008)


"""
================================================================================
补充说明：运行方式与常见问题
================================================================================
1. 运行命令：
   python -m agent_learn.A2A_base.a2a_case.weather_agent

2. 预期输出（启动时）：
   [WeatherAgentServer] 已启动，在 http://127.0.0.1:5008
   * Running on http://127.0.0.1:5008 (Press CTRL+C to quit)

3. 测试客户端（配合 Router 或 main.py 协调器调用）：
   from python_a2a import A2AClient
   client = A2AClient("http://127.0.0.1:5008")
   # 注意：需要构造符合 A2A 协议的 Task 对象
   result = client.send_task(...)

4. 常见问题：
   Q: 为什么这里不用 to_a2a_server 自动转换？
   A: 因为天气查询通常涉及固定的数据源（API/DB），使用手写逻辑更可靠、
      成本更低（不需要 LLM 参与），且便于处理复杂的异常情况。

   Q: 天气数据是写死的，如何对接真实 API？
   A: 将 try 块中的 weather_result = {...} 替换为：
      import requests
      resp = requests.get(f"https://api.weather.com?city={query}")
      weather_result = resp.json()
      其余 A2A 封装代码完全无需改动。

   Q: 为什么要使用 TaskStatus 和 TaskState？
   A: 这是 A2A 协议的标准规范。调用方通过检查状态码就知道任务是成功了、
      失败了还是正在运行中。如果不设置，调用方会因超时而抛出异常。

   Q: artifacts 为什么要包两层（列表+parts）？
   A: 为了支持多部分内容。例如，一个任务可以同时返回 "天气晴"（文本）
      和一张地图图片（二进制），这在复杂 Agent 交互中非常实用。

5. 与完整案例的关系：
   本文件是 A2A 实战案例的“执行层”之一。
   完整案例包含：
       - router_A2Aagent_Server.py：LLM 路由服务器
       - weather_agent.py（本文件）：天气查询专家 Agent
       - ticket_agent.py：票务预订专家 Agent
       - main.py：主控协调器，整合所有组件

   在下一节课中，我们将编写 ticket_agent.py，其结构与本文件几乎一致，
   体现了 A2A 协议下“统一接口，多样实现”的设计理念。

================================================================================
"""