"""
=======================================================================
            A2A 协议核心概念 -> A2AServer 代理服务器
=======================================================================
1. 本脚本做什么?
    演示如何使用 A2AServer类, 快速构建1个A2A服务端.
    A2AServer是 Server Agent的'运行环境', 负责接收 Client Agent的请求,
    管理任务的生命周期, 并将业务逻辑(handle_task) 与 网络通信解耦.

2. A2AServer 到底是什么?
    它是A2A协议的核心实现类, 用于构建 代理服务器.
    它继承自 BaseA2AServer, 提供了开箱即用的任务处理, 消息管理和路由设置.
    通俗理解:
        - 你开了1家"票务处理中心"     -> Server Agent
        - A2AServer               -> 就是你租的"办公室" (基础设施)
        - handle_task             -> 就是你的"办公室"  (业务逻辑入口)
"""


# todo 1：导入依赖
# 说明：从 python_a2a 包中导入必要的类
#       A2AServer：核心服务器类
#       run_server：启动服务器的函数
#       AgentCard：代理名片
#       AgentSkill：代理技能
#       TaskStatus：任务状态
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
# 说明：AgentCard 是 Server Agent 的"身份证"，描述了 Agent 的名称、地址和能力
#       这是 Client Agent 进行"能力发现"时获取的关键信息

# 1. 创建一个 AgentSkill 实例（表示"预订票务"这个技能）
ticket_skill = AgentSkill(
    name="book_ticket",
    description="预订票务"
)

# 2. 创建 AgentCard 实例
#    name="TicketAgentServer"：Agent 的名称
#    description="票务代理"：Agent 的简要描述
#    url="http://127.0.0.1:5009/a2a"：Agent 的服务地址
#        注意：/a2a 是 A2A 协议的默认端点，Client Agent 通过此 URL 发送请求
#    skills=[ticket_skill]：Agent 拥有的技能列表
ticket_card = AgentCard(
    name="TicketAgentServer",
    description="票务代理",
    url="http://127.0.0.1:5009/a2a",
    skills=[ticket_skill]
)


# todo 3：自定义 A2AServer 子类
# 说明：通过继承 A2AServer 并重写 handle_task 方法来实现业务逻辑
#       这是 A2AServer 框架的核心设计模式——"框架提供基础设施，开发者提供业务逻辑"

class TicketServer(A2AServer):
    """
    自定义票务服务器类
    继承自 A2AServer，只需重写 handle_task 方法即可
    """

    def __init__(self):
        """
        构造函数
        调用父类构造函数，传入 AgentCard 对象
        """
        # 1. 调用父类初始化方法，传入 AgentCard
        #    父类会利用 AgentCard 进行服务注册和能力暴露
        super().__init__(agent_card=ticket_card)

    def handle_task(self, task):
        """
        处理任务的业务逻辑方法（核心方法）

        参数：
            task（Task）：A2A 协议的任务对象，由框架自动解析传入

        返回：
            task（Task）：处理后的任务对象

        工作流程：
            ① 打印当前任务状态（便于调试）
            ② 这里可以添加业务逻辑（如调用 MCP 工具、查询数据库等）
            ③ 返回任务对象（框架会自动序列化并返回给 Client Agent）

        注意：
            在实际项目中，此方法通常包含：
            - 解析 task 中的 Message，获取用户输入
            - 调用外部服务或执行计算
            - 更新 task.status（如从 SUBMITTED 变为 COMPLETED）
            - 生成 Artifact（执行结果）
        """
        print(f"任务状态：{task.status.state}")
        return task


# todo 4：启动服务器
# 说明：A2AServer 的入口点，创建服务器实例并启动
#       run_server 函数会阻塞当前线程，直到用户按 Ctrl+C 停止

if __name__ == "__main__":
    # 1. 实例化自定义服务器
    server = TicketServer()

    # 2. 打印服务创建信息
    print(f"[{server.agent_card.name}] 创建服务成功")

    # 3. 启动服务器
    #    参数说明：
    #       server：A2AServer 实例
    #       host="127.0.0.1"：监听地址（仅本机访问）
    #       port=5009：监听端口
    #       debug=False：关闭调试模式（生产环境建议关闭）
    run_server(server, host="127.0.0.1", port=5009, debug=False)

    # 注意：运行到此处后，程序会进入阻塞状态，持续监听请求
    # 按下 Ctrl+C 即可停止服务器

