"""
=================================================================================
            A2A串行协作 -> 主控协调器
=================================================================================
1. 当前脚本做了什么?
    实现1个主控协调器, 负责串联调用多个A2A Agent.
    完成"查天气 -> 订票"的串行任务流

    这是A2A串行协作案例的核心控制器, 它展示了:
        - 如何通过 AgentNetwork管理多个Agent
        - 如何将1个 Agent的输出作为另一个Agent的输入
        - 如何构建串行任务流.

"""


# todo 1：导入依赖
# 说明：导入异步 I/O、A2A 核心组件、JSON、UUID、时间模块
import asyncio
from python_a2a import AgentNetwork, A2AClient, Task, Message, MessageRole, TextContent
import json
import uuid
from time import sleep


# todo 2：异步主函数
# 说明：这是整个串行任务流的核心控制函数
async def main():
    # ============================================================
    # 步骤1：初始化 AgentNetwork 并注册专家 Agent
    # ============================================================

    # 1.1 创建 AgentNetwork 实例，用于管理 Agent 集合
    #     类似于一个“通讯录”，记录所有可用的 Agent 及其地址
    network = AgentNetwork(name="TravelOrchestrator")

    # 1.2 添加票务 Agent（端口 5009）
    #     network.add(agent_name, agent_url) 会自动获取 AgentCard 并缓存
    network.add("TicketAgent", "http://127.0.0.1:5009")

    # 1.3 添加天气 Agent（端口 5008）
    network.add("WeatherAgent", "http://127.0.0.1:5008")

    # 1.4 打印已注册的 Agent 信息
    print("[主控日志] AgentNetwork 初始化完成，已添加专家代理：")
    for agent_info in network.list_agents():
        print(json.dumps(agent_info, indent=4, ensure_ascii=False))
    print("-" * 50)


    # ============================================================
    # 步骤2：执行串行任务流
    # ============================================================

    # 2.1 任务一：查询天气
    weather_query = "北京的天气怎么样"  # 用户请求（可扩展为动态输入）
    print(f"[主控日志] 串行任务第一步：向 WeatherAgent 查询天气 -> '{weather_query}'")

    # 获取 WeatherAgent 的客户端
    weather_client = network.get_agent("WeatherAgent")

    # 创建消息和任务
    #    Message 是 A2A 协议中的通信载体，包含内容和角色
    message_weather = Message(
        content=TextContent(text=weather_query),
        role=MessageRole.USER
    )
    #    Task 是任务容器，需要唯一 ID
    task_weather = Task(
        id="task-" + str(uuid.uuid4()),
        message=message_weather.to_dict()      # 转为字典格式
    )

    # 发送任务并等待结果（异步等待）
    #    send_task_async() 发送任务并返回最终的 Task 对象（包含 Artifacts）
    weather_result_task = await weather_client.send_task_async(task_weather)

    # 模拟处理延迟（展示串行执行）
    sleep(1)

    # 从返回的任务中解析天气信息
    weather_info = "未知天气"
    try:
        # 获取 Artifacts 列表中的第一个产物
        weather_parts = weather_result_task.artifacts[0]["parts"]
        # 检查是否为文本类型
        if weather_parts and weather_parts[0].get("type") == "text":
            weather_info = weather_parts[0].get("text")
            print(f"[主控日志] 收到 WeatherAgent 的结果: '{weather_info}'")
    except Exception as e:
        print(f"[主控日志] 解析天气结果出错: {e}")


    # 2.2 任务二：根据天气结果预订火车票
    #    将上一个 Agent 的输出作为下一个 Agent 的输入（关键步骤）
    print(f"\n[主控日志] 串行任务第二步：根据天气结果决定预订火车票")

    # 构造新的查询，包含天气信息作为上下文
    ticket_query = f"预订一张从北京到上海的火车票，当前天气是：{weather_info}"
    print(f"[主控日志] 传递给 TicketAgent 的查询为: '{ticket_query}'")

    # 获取 TicketAgent 的客户端
    ticket_client = network.get_agent("TicketAgent")

    # 创建新的任务
    message_ticket = Message(
        content=TextContent(text=ticket_query),
        role=MessageRole.USER
    )
    task_ticket = Task(
        id="task-" + str(uuid.uuid4()),
        message=message_ticket.to_dict()
    )

    # 发送任务并获取最终结果
    ticket_result_task = await ticket_client.send_task_async(task_ticket)
    sleep(1)  # 模拟处理延迟

    # 打印最终结果（美化输出）
    print(f"\n[主控日志] 收到 TicketAgent 的最终结果：")
    print(json.dumps(ticket_result_task.to_dict(), indent=4, ensure_ascii=False))
    print("-" * 50)

    print("[主控日志] 所有串行任务完成！")


# todo 3：程序入口
if __name__ == "__main__":
    # 提醒用户确保相关服务已启动
    print("请确保 weather_agent.py 和 ticket_agent.py 正在运行...")
    print("=" * 60)

    # 运行异步主函数
    asyncio.run(main())


"""
================================================================================
补充说明：运行方式与常见问题
================================================================================
1. 运行前提（顺序很重要！）：
   Step 1: 启动 WeatherAgentServer（weather_agent.py）监听 5008
   Step 2: 启动 TicketAgentServer（ticket_agent.py）监听 5009
   Step 3: 运行本主控协调器（main_orchestrator.py）

2. 运行命令：
   python -m agent_learn.A2A_base.a2a_serial.main_orchestrator

3. 预期输出（示例）：
   ============================================================
   请确保 weather_agent.py 和 ticket_agent.py 正在运行...
   ============================================================
   [主控日志] AgentNetwork 初始化完成，已添加专家代理：
   [
       {
           "name": "TicketAgent",
           "url": "http://127.0.0.1:5009",
           ...
       },
       {
           "name": "WeatherAgent",
           "url": "http://127.0.0.1:5008",
           ...
       }
   ]
   --------------------------------------------------
   [主控日志] 串行任务第一步：向 WeatherAgent 查询天气 -> '北京的天气怎么样'
   [主控日志] 收到 WeatherAgent 的结果: '{"温度": 30, "天气": "晴天"}'

   [主控日志] 串行任务第二步：根据天气结果决定预订火车票
   [主控日志] 传递给 TicketAgent 的查询为: '预订一张从北京到上海的火车票，当前天气是：{"温度": 30, "天气": "晴天"}'
   [主控日志] 收到 TicketAgent 的最终结果：
   {
       "artifacts": [
           {
               "parts": [
                   {
                       "type": "text",
                       "text": "上海到北京的火车票已经预订成功！  G1001,10车1A "
                   }
               ]
           }
       ],
       "status": {
           "state": "completed"
       }
   }
   --------------------------------------------------
   [主控日志] 所有串行任务完成！

4. 常见问题：
   Q: 如果 WeatherAgent 未启动，会怎样？
   A: send_task_async 会抛出连接异常，整个流程中断。
      实际项目中应添加重试或降级逻辑。

   Q: 如何使查询更灵活（如动态输入城市）？
   A: 可从命令行参数或配置文件读取城市名称，构建动态查询。

   Q: 如果 TicketAgent 需要更复杂的参数（如日期、座位）怎么办？
   A: 可在主控中解析天气结果后，构造包含多字段的结构化查询，
      或直接使用 JSON 格式传递完整参数。

   Q: 为什么使用 sleep(1)？
   A: 仅用于模拟处理延迟，展示串行执行效果。实际生产环境不需要。

   Q: 能否并行执行多个任务？
   A: 可以，但本示例聚焦串行，展示依赖关系。并行执行可使用 asyncio.gather()。

5. 知识体系回顾（A2A 串行协作完整案例总结）：
    ┌─────────────────────────────────────────────────────────────┐
    │               A2A 串行协作完整案例（共 3 个文件）           │
    ├─────────────────────────────────────────────────────────────┤
    │  文件1: weather_agent.py                                  │
    │         → 天气查询 Agent，监听 5008                       │
    │  文件2: ticket_agent.py                                  │
    │         → 票务预订 Agent，监听 5009                       │
    │  文件3: main_orchestrator.py（本文件）                    │
    │         → 主控协调器，串联执行查天气 → 订票              │
    └─────────────────────────────────────────────────────────────┘

    通过这三个文件的组合，我们实现了完整的串行协作模式，
    这是构建复杂多智能体系统的基础能力。
================================================================================
"""