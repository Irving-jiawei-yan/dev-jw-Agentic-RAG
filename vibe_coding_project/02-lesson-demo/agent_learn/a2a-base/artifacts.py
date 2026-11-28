"""
=======================================================================
            A2A 协议核心概念 -> Artifacts 任务产物
=======================================================================
1. 本小结内容是什么?
    演示如何在A2A服务端中使用 Artifacts(任务产物) 来返回职务执行结果.
    Artifacts是 Task对象的核心字段之一,  用于存储任务执行后的输出产物
    是Client Agent获取Server Agent处理结果的重要途径.

2. Artifacts到底什么?
    Artifacts是A2A协议中Task对象的1个字段, 类型为: 列表 List
    每个元素代表1个产物对象, 用于存放任务执行结束后产生的各种类型的结果数据.
    通俗理解:
        你去餐厅点餐      ->   发起 Task
        厨师做好菜        ->  任务执行
        服务员把菜端给你   (Artifacts 就是那道菜)


3. 常见问答
    Q: Artifacts 为什么是列表?
    A: 一个任务可能产生多个结果 -> 如: 同时返回文本和图表, 列表允许存储多个产物.


"""

# todo 1：导入依赖
# 说明：从 python_a2a 包中导入必要的类
#       A2AServer：核心服务器类
#       run_server：启动服务器的函数
#       AgentCard：代理名片
#       AgentSkill：代理技能
#       TaskStatus：任务状态对象
#       TaskState：任务状态枚举
from python_a2a import (
    A2AServer,
    run_server,
    AgentCard,
    AgentSkill,
    TaskStatus,
    TaskState
)


# todo 2：创建 AgentCard（代理名片）
# 说明：AgentCard 是 Server Agent 的“身份证”，描述了 Agent 的名称、地址和能力
#       这是 Client Agent 进行“能力发现”时获取的关键信息

# 1. 创建一个 AgentSkill 实例（表示“预订票务”这个技能）
ticket_skill = AgentSkill(
    name="book_ticket",
    description="预订票务"
)

# 2. 创建 AgentCard 实例
#    name="TicketAgentServer"：Agent 的名称
#    description="票务代理"：Agent 的简要描述
#    url="http://127.0.0.1:5010"：Agent 的服务地址（注意这里没有 /a2a，但 run_server 会自动处理）
#    skills=[ticket_skill]：Agent 拥有的技能列表
ticket_card = AgentCard(
    name="TicketAgentServer",
    description="票务代理",
    url="http://127.0.0.1:5010",
    skills=[ticket_skill]
)


# todo 3：自定义 A2AServer 子类
# 说明：通过继承 A2AServer 并重写 handle_task 方法来实现业务逻辑
#       本示例演示了如何从 Task 中提取用户查询，模拟处理，并通过 Artifacts 返回结果

class TicketServer(A2AServer):
    """自定义票务服务器类，处理订票请求并返回 Artifacts"""

    def __init__(self):
        """构造函数，传入 AgentCard 给父类"""
        # 调用父类初始化方法，传入 AgentCard
        super().__init__(agent_card=ticket_card)

    def handle_task(self, task):
        """
        处理任务的业务逻辑方法（核心方法）

        参数：
            task（Task）：由 A2AServer 框架自动解析传入的 Task 对象

        返回：
            task（Task）：处理后的 Task 对象（包含更新的状态和 Artifacts）

        工作流程：
            ① 从 task.message 中提取用户查询文本
            ② 根据查询内容模拟业务处理（判断目的地和出发地）
            ③ 构造结果文本
            ④ 将结果封装为 Artifacts 列表
            ⑤ 更新任务状态为 COMPLETED
            ⑥ 打印日志并返回 task
        """
        # 1. 打印收到的 Task 对象（便于调试）
        print("收到A2A任务的task:=>", task)

        # 2. 从 Task 的 message 中提取用户查询文本
        #    Task 的 message 字段包含 Client Agent 发起的请求内容
        #    这里使用安全访问方式，避免 KeyError
        query = (task.message or {}).get("content", {}).get("text", "")

        # 3. 模拟业务处理：根据查询内容生成结果
        #    这里可以替换为真实业务逻辑（如调用 MCP 工具、查询数据库等）
        if "上海" in query and "北京" in query:
            # 如果查询中包含“上海”和“北京”，模拟预订成功
            train_result = "上海到北京的火车票已经预订成功！  G1001,10车1A "
            task.artifacts = [{"parts": [{"type": "text", "text": train_result}]}]
            task.status = TaskStatus(state=TaskState.COMPLETED)
        else:
            # 否则提示用户提供明确的出发地和目的地
            train_result = "请输入明确的出发地和目的地。"
            task.artifacts = [{"parts": [{"type": "text", "text": train_result}]}]
            task.status = TaskStatus(state=TaskState.INPUT_REQUIRED, message={"info": train_result})

        # 4. 构造 Artifacts 列表，封装结果
        #    Artifacts 是一个列表，每个元素是一个字典，包含 "parts" 键
        #    "parts" 是一个列表，每个 part 是一个字典，包含 "type" 和对应数据
        #    这里使用了 "text" 类型，表示纯文本结果
        task.artifacts = [
            {
                "parts": [
                    {"type": "text", "text": train_result}
                ]
            }
        ]

        # 5. 更新任务状态为 COMPLETED
        #    使用 TaskStatus 对象封装状态和可选消息
        task.status = TaskStatus(state=TaskState.COMPLETED)

        # 6. 打印日志，便于调试
        print(f"[{self.agent_card.name} 日志] 任务处理完毕")
        print(f"[{self.agent_card.name} 日志] 输出结果task: {task}")
        print(f"[{self.agent_card.name} 日志] 输出结果task.artifacts: {task.artifacts}")

        # 7. 返回处理后的 Task
        #    A2AServer 框架会自动将返回的 Task 序列化为 JSON 响应，返回给 Client Agent
        return task


# todo 4：启动服务器
# 说明：创建服务器实例并启动，阻塞监听请求

if __name__ == "__main__":
    # 1. 实例化自定义服务器
    server = TicketServer()

    # 2. 打印启动信息
    print(f"[{server.agent_card.name}] 启动成功，服务地址: {server.agent_card.url}")

    # 3. 启动服务器
    #    参数说明：
    #       server：A2AServer 实例
    #       host="127.0.0.1"：监听地址（仅本机访问）
    #       port=5010：监听端口（与 AgentCard 中的 URL 端口一致）
    #       debug=True：开启调试模式（方便开发调试，生产环境建议关闭）
    run_server(server, host="127.0.0.1", port=5010, debug=True)

    # 注意：运行到此处后，程序会进入阻塞状态，持续监听请求
    # 按下 Ctrl+C 即可停止服务器
