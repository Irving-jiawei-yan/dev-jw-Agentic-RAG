


# todo 1：导入依赖
# 说明：导入 A2A 协议的核心基类和运行函数，以及任务状态管理模块
from python_a2a import A2AServer, run_server, AgentCard, AgentSkill, TaskStatus, TaskState


# todo 2：创建 AgentCard（服务名片）
# 说明：定义该 Agent 的身份信息、服务地址和技能列表。
#       与 WeatherAgentServer 形成对称，端口使用 5009 以示区分。
ticket_card = AgentCard(
    name="TicketAgentServer",
    description="一个可以预订票务的专家 Agent。",
    url="http://127.0.0.1:5009",
    version="1.0.0",
    skills=[
        AgentSkill(
            name="book_ticket",
            description="预订票务"
            # 注：此处未提供 examples，可在后续迭代中补充，
            # 如 examples=["订一张上海到北京的高铁票"]
        )
    ]
)


# todo 3：定义票务 Agent 服务器类
# 说明：继承 A2AServer，通过重写 handle_task 方法实现票务预订逻辑。
#       类名使用 TicketServer（与 weather_agent.py 的命名风格保持一致）。
class TicketServer(A2AServer):
    def __init__(self):
        # 将上一步定义的名片传入父类，完成服务注册
        super().__init__(agent_card=ticket_card)

    # todo 4：重写 handle_task 核心逻辑
    # 说明：这是 A2A 服务器的“心脏”函数。
    #       输入：A2A Task 对象（包含用户消息、上下文等）
    #       输出：处理完毕的 Task 对象（包含结果 Artifacts 和最终状态）
    def handle_task(self, task):
        # 4.1 请求解析（防御性编程）
        #     从嵌套的字典结构中安全提取用户输入的文本。
        print("收到A2A任务的task:=>", task)
        query = (task.message or {}).get("content", {}).get("text", "")
        print(f"[{self.agent_card.name} 日志] 收到 A2A 任务: '{query}'")

        # 4.2 业务决策：判断是否同时包含出发地和目的地关键词
        #     注：这里使用了最简单的关键词匹配策略。
        #     在实际项目中，可以接入 NLU 模块提取实体（出发地/目的地），
        #     或者直接调用 MCP 工具进行真正的票务预订操作。
        if "上海" in query and "北京" in query:
            # 模拟票务预订结果（真实场景可替换为调用第三方票务 API）
            train_result = "上海到北京的火车票已经预订成功！  G1001,10车1A "
        else:
            train_result = "请输入明确的出发地和目的地。"

        # 4.3 封装输出（Artifacts）与状态更新
        #     将结果字符串包装为符合 A2A 规范的 artifacts 格式。
        print(f"[{self.agent_card.name} 日志] 返回结果: {train_result}")
        task.artifacts = [{"parts": [{"type": "text", "text": train_result}]}]
        task.status = TaskStatus(state=TaskState.COMPLETED)

        # 4.4 日志输出（便于调试）
        #     带 Agent 名前缀的日志帮助追踪分布式调用链路。
        print(f"[{self.agent_card.name} 日志] 任务处理完毕")
        print(f"[{self.agent_card.name} 日志] 输出结果task: {task}")
        print(f"[{self.agent_card.name} 日志] 输出结果task.artifacts: {task.artifacts}")
        return task


# todo 5：程序入口
# 说明：实例化服务器并运行，绑定到 127.0.0.1:5009。
#       该服务将阻塞主线程，持续监听 A2A 请求。
if __name__ == "__main__":
    server = TicketServer()
    print(f"[{server.agent_card.name}] 启动成功，服务地址: {server.agent_card.url}")
    run_server(server, host="127.0.0.1", port=5009)


"""
================================================================================
补充说明：运行方式与常见问题
================================================================================
1. 运行命令：
   python -m agent_learn.A2A_base.a2a_case.ticket_agent

2. 预期输出（启动时）：
   [TicketAgentServer] 启动成功，服务地址: http://127.0.0.1:5009
   * Running on http://127.0.0.1:5009 (Press CTRL+C to quit)

3. 测试客户端（配合 Router 或 main.py 协调器调用）：
   from python_a2a import A2AClient
   client = A2AClient("http://127.0.0.1:5009")
   result = client.ask("订一张上海到北京的火车票")
   print(result)   # "上海到北京的火车票已经预订成功！  G1001,10车1A"

4. 常见问题：
   Q: 为什么票务 Agent 的判断逻辑是 if "上海" in query and "北京" in query？
   A: 这是一种极简演示。在实际项目中，通常会使用更智能的实体识别（如
      使用 LLM 或正则表达式提取出发地和目的地），避免硬编码关键词顺序。

   Q: 如果想支持更多城市（如广州-深圳）怎么办？
   A: 可以在 if 条件中增加更多的城市名组合判断，或者引入外部词库。
      更推荐的方式是使用 MCP 工具，由工具层统一处理自然语言解析。

   Q: 这个 Agent 有状态吗（比如记录已预订的票务信息）？
   A: 当前版本是无状态的。在实际生产环境中，通常会在 handle_task 中
      将预订信息写入数据库，实现状态持久化。

   Q: 为什么 ticket_agent 的结构和 weather_agent 如此相似？
   A: 这正是 A2A 协议设计的核心优势——统一的通信接口让不同功能的
      Agent 可以像乐高积木一样自由组合，主控协调器无需关心内部差异。

5. 与完整案例的关系：
   本文件是 A2A 实战案例的“执行层”之二。
   完整案例包含：
       - router_A2Aagent_Server.py：LLM 路由服务器
       - weather_agent.py：天气查询专家 Agent
       - ticket_agent.py（本文件）：票务预订专家 Agent
       - main.py：主控协调器，整合所有组件

   至此，我们已经完成了两个专家 Agent 的编写。在下一节课中，
   我们将编写 main.py 主控协调器，将 Router、WeatherAgent、TicketAgent
   三者串联起来，形成一个完整的旅行助手系统。

================================================================================
"""