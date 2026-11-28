"""
===============================================================================
                A2A实战案例 -> 主控协调器(总调度层)
===============================================================================
1. 当前脚本要做什么?
    实现1个主控协调器(main.py), 作为整个 A2A 旅游助手系统的主入口.
    它通过 AgentNetwork 管理所有专家Agent的的服务地址, 利用 AIAgentRouter结合LLM进行智能路由决策
    将用户查询分发到对应的专家Agent, 并汇聚返回结果.

    本文件是整个A2A实战案例的"胶水层", 将Router, WeatherAgent, TicketAgent的三个独立服务串联成1个完整的旅行助手系统.

2. 当前脚本在A2A实战案例中的位置 -> 做顶层调度.

                                main.py  主控协调器
                        - 创建 AgentNetwork 服务注册表
                        - 创建 AIAgentRouter 智能路由器
                        - 循环处理用户查询, 分发任务并聚合结果.
                                    ↓
                                    ↓   路由决策: 通过A2A协议通信
                                    ↓
                            router_a2a_agent_server.py  路由决策层
                            基于LLM的路由服务, 监听端口 5555
                            接收主控的路由请求, 返回目标 Agent名称 和 置信度
                                    ↓
                                    ↓
                                    ↓
     WeatherAgentServer(5008)     <--->    TicketAgentServer(5009)
        天气查询专家                                  票务预定专家
        执行具体的天气查询任务                          执行具体的票务预定任务

    本文件是A2A实战案例的"总调度层", 负责:
        - 初始化 AgentNetwork, 注册所有专家Agent的URL
        - 创建AIAgentRouter，连接LLM路由服务器
        - 遍历测试查询, 完成"路由决策 -> 任务分发 -> 结合聚合"全流程.

"""

# todo 1：导入依赖
# 说明：导入 A2A 协议的核心客户端组件、异步支持、JSON 序列化和 UUID 生成。
#       AgentNetwork：管理多个 Agent 的服务注册表
#       AIAgentRouter：结合 LLM 进行智能路由决策
#       A2AClient：向指定 Agent 发送任务的客户端
#       Task / Message / MessageRole / TextContent：A2A 协议的数据结构
import asyncio
from python_a2a import AgentNetwork, AIAgentRouter, A2AClient, Task, Message, MessageRole, TextContent
import json
import uuid
from time import sleep


# todo 2：异步主函数
# 说明：整个程序的入口，负责初始化网络、路由器，并执行测试查询。
async def main():
    # 2.1 创建 AgentNetwork（服务注册表）
    #     作用：维护 Agent 名称到 URL 的映射，提供服务发现功能。
    #     名称 "TravelAgentNetwork" 用于标识该网络实例。
    network = AgentNetwork(name="TravelAgentNetwork")

    # 添加票务代理（端口 5009）
    network.add("TicketAgent", "http://127.0.0.1:5009")

    # 添加天气代理（端口 5008）
    network.add("WeatherAgent", "http://127.0.0.1:5008")

    print("[主控日志] AgentNetwork 初始化完成，已添加代理：")
    for agent_info in network.list_agents():
        print(json.dumps(agent_info, indent=4, ensure_ascii=False))
    print("-" * 50)

    # 2.2 创建 AIAgentRouter（智能路由器）
    #     作用：接收用户查询，调用 LLM 路由服务器进行意图识别，
    #     返回最适合处理该查询的 Agent 名称及其置信度。
    #     注意：llm_client 参数传入的是 A2AClient，连接 Router Agent（端口 5555）。
    #     Router Agent 内部使用 LLM 进行路由决策。
    router = AIAgentRouter(
        llm_client=A2AClient("http://localhost:5555"),  # 连接 router_A2Aagent_Server
        agent_network=network
    )

    # 2.3 准备测试查询列表
    #     包含两类典型场景：天气查询 和 票务预订，用于验证路由准确性。
    queries = [
        "帮我查下北京的天气",              # 预期路由到 WeatherAgent
        "预订一张从北京到上海的火车票"      # 预期路由到 TicketAgent
    ]

    # 2.4 循环处理每个查询
    #     完整演示：路由决策 -> 任务分发 -> 结果聚合 的全流程。
    for query in queries:
        print(f"[主控日志] 用户查询: '{query}'")

        # 步骤 1：使用路由器选择目标 Agent
        #         router.route_query() 内部会调用 LLM 路由服务器，
        #         返回 (agent_name, confidence) 元组。
        agent_name, confidence = router.route_query(query)
        print(f"[主控日志] 路由结果: {agent_name} (置信度: {confidence})")

        if agent_name:
            # 步骤 2：从网络获取目标 Agent 的客户端
            agent_client = network.get_agent(agent_name)
            if agent_client:
                # 步骤 3：构造 A2A 协议的消息和任务
                #          Message：封装用户查询内容
                #          Task：包含任务 ID 和消息，是 A2A 协议的基本工作单元
                message = Message(
                    content=TextContent(text=query),
                    role=MessageRole.USER
                )
                task = Task(
                    id="task-" + str(uuid.uuid4()),          # 生成唯一任务 ID
                    message=message.to_dict()                # 转换为字典格式
                )

                # 步骤 4：异步发送任务并等待响应
                #          send_task_async 是 A2AClient 的异步方法，
                #          target Agent 处理完成后返回包含 artifacts 的 Task。
                try:
                    result = await agent_client.send_task_async(task)
                    sleep(5)  # 等待一下确保响应完全接收（注：生产环境建议使用 asyncio.sleep）
                    print("[主控日志] 收到完整响应：")
                    print(json.dumps(result.to_dict(), indent=4, ensure_ascii=False))
                except Exception as e:
                    # 异常处理：网络不通、Agent 未启动等情况
                    print(f"[主控日志] 错误：无法连接到代理 - {e}")
            else:
                print(f"[主控日志] 错误：无法获取代理客户端 - {agent_name}")
        else:
            print("[主控日志] 错误：路由未能匹配到任何代理")


# todo 3：程序入口
# 说明：运行异步主函数。
#       重要前提：请确保 weather_agent.py、ticket_agent.py、router_A2Aagent_Server.py
#       三个服务均已启动并正在运行。
if __name__ == "__main__":
    # 温馨提示：运行前请确保其他三个服务已启动
    print("[主控日志] ========================================")
    print("[主控日志] 请确保以下服务已启动：")
    print("[主控日志]   1. weather_agent.py  (端口 5008)")
    print("[主控日志]   2. ticket_agent.py   (端口 5009)")
    print("[主控日志]   3. router_A2Aagent_Server.py (端口 5555)")
    print("[主控日志] ========================================")
    asyncio.run(main())


"""
================================================================================
补充说明：运行方式与常见问题
================================================================================
1. 启动顺序（非常重要！）：
   # 终端 1：启动天气 Agent
   python -m agent_learn.A2A_base.a2a_case.weather_agent

   # 终端 2：启动票务 Agent
   python -m agent_learn.A2A_base.a2a_case.ticket_agent

   # 终端 3：启动路由 Agent（LLM 路由服务器）
   python -m agent_learn.A2A_base.a2a_case.router_A2Aagent_Server

   # 终端 4：运行主控协调器
   python -m agent_learn.A2A_base.a2a_case.main

2. 预期输出（成功路由到天气 Agent）：
   [主控日志] 用户查询: '帮我查下北京的天气'
   [主控日志] 路由结果: WeatherAgent (置信度: 0.95)
   [主控日志] 收到完整响应：
   {
       "id": "task-xxx",
       "status": {"state": "completed"},
       "artifacts": [{"parts": [{"type": "text", "text": {"温度": 30, "天气": "晴天"}}]}]
   }

3. 常见问题：
   Q: 运行 main.py 时报错 "Connection refused"？
   A: 表示某个 Agent 服务未启动。请检查是否已按顺序启动所有 3 个服务，
      并确认端口未被占用（5008、5009、5555）。

   Q: AIAgentRouter 的路由原理是什么？
   A: router.route_query(query) 内部会构造一个包含所有 Agent 描述的 Prompt，
      发送给 LLM 路由服务器（5555），让 LLM 分析用户意图并返回最匹配的 Agent 名称。
      这是一种基于自然语言理解的“软路由”，比传统的关键词匹配更灵活。

   Q: 为什么使用 sleep(5) 而不是 asyncio.sleep(5)？
   A: 本示例中使用 sleep(5) 是为了演示同步等待的效果。
      在实际生产环境中，建议使用 await asyncio.sleep(5) 避免阻塞事件循环。

   Q: 如何添加新的专家 Agent？
   A: 只需三步：
      ① 编写新的 Agent 类（继承 A2AServer），启动在某个端口；
      ② 在 main.py 中用 network.add("新Agent名", "http://...") 注册；
      ③ 在测试查询列表中加入对应的测试用例。
      无需修改其他代码，体现了 A2A 协议的良好扩展性。

   Q: 置信度（confidence）是如何计算的？
   A: 由 Router Agent 中的 LLM 根据分析的确定程度给出。
      通常取值 0~1 之间，值越高表示 LLM 越确定该查询应路由到对应 Agent。

4. 与完整案例的关系：
   本文件是 A2A 实战案例的“总调度层”，也是整个旅行助手系统的入口。
   完整案例包含：
       - router_A2Aagent_Server.py：LLM 路由服务器
       - weather_agent.py：天气查询专家 Agent
       - ticket_agent.py：票务预订专家 Agent
       - main.py（本文件）：主控协调器，整合所有组件

   至此，我们已经完成了全部四个脚本的编写。运行 main.py 即可看到一个
   完整的、基于 A2A 协议的智能旅行助手系统在本地运转。

5. 扩展思考（课后作业方向）：
   - 如果我想增加一个“酒店预订”Agent，需要修改哪些文件？
   - 如何让 Router Agent 支持多轮对话（上下文记忆）？
   - 如果将 sleep(5) 改为 asyncio.sleep(5)，对程序行为有何影响？

================================================================================
"""