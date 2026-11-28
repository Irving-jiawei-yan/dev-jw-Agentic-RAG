"""
=======================================================================
            A2A 协议核心概念 -> Task任务
=======================================================================
1. 本脚本做什么?
    演示A2A协议中 Task(任务) 的概念和用法.
    Task是A2A协议中任务管理的核心实体, 由 Client Agent创建.
    Server Agent维护其状态, 是A2A协议中 "任务与状态管理"的基础.

2. Task到底是什么?
    Task是1个具有明确状态的实体, 由Client Agent创建并发起.
    其状态由Server Agent负责维护 和 更新, 每个Task都旨在实现1个特定的目标 或者 结果.

    通俗理解:
        - Task         =    1张"任务工单"
        - Client Agent =    '派单员'(创建任务)
        - Server Agent =    '执行者'(处理任务, 更新状态)
        - Artifact     =    '交付成果'(任务执行后产生的输出)

3. 实际应用场景:
    在真实的A2A系统重, Client Agent创建Task后, Server Agent会根据任务类型和状态逐步处理,
    并通过Message 和 Client Agent通信, 最终生成 Artifact 返回结果. Task是整个协作过程的"容器",
    承载了从 发起 到 完成的 所有状态和信息.
"""

# todo 1：导入依赖
# 说明：从 python_a2a 包中导入 Task、Message、MessageRole、TextContent
#       Task：任务实体
#       Message：任务中的通信消息
#       MessageRole：消息角色（USER/AGENT/SYSTEM）
#       TextContent：文本内容（消息的具体内容）
from python_a2a import Task, Message, MessageRole, TextContent


# todo 2：创建消息（Message）
# 说明：Message 是 Task 中的通信载体，用于在 Client Agent 和 Server Agent 之间交换信息

# 1. 创建文本内容对象
#    TextContent 表示消息的文本内容
content = TextContent(text="查询天气")

# 2. 创建消息对象
#    content：消息内容（TextContent 对象）
#    role：消息角色（MessageRole.USER 表示用户发的消息）
message = Message(
    content=content,
    role=MessageRole.USER
)


# todo 3：创建任务（Task）
# 说明：将 Message 传入 Task，创建任务实体
#       Task 是 A2A 协议中任务管理的核心实体

# 1. 创建 Task 对象
#    message=message.to_dict()：将 Message 对象转为字典传入
#    注意：Task 的构造方法接收的是消息的字典表示，而不是 Message 对象本身
task = Task(message=message.to_dict())


# todo 4：调试输出
# 说明：打印 Task 对象信息，验证创建结果

# 1. 打印 Task 对象
#    可以看到 Task 的 id、sessionId、status、message 等信息
print(task)

