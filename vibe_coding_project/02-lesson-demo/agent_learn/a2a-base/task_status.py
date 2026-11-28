"""
=======================================================================
            A2A 协议核心概念 -> TaskStatus 任务状态对象
=======================================================================
1. 本脚本做什么?
    演示A2A协议中 TaskStatus(任务状态对象)的概念和用法.
    TaskStatus是 TaskState的"包装器", 它不仅仅包含状态枚举值,
    还附加了消息和时间戳等动态信息, 用于更完整的描述任务的当前状态.

2. TaskStatus到底是什么?
    TaskStatus是A2A任务的当前状态对象, 是任务处理的动态表示.
    它包含三个核心组成部分:
        state(TaskState):   任务状态枚举(必选)
        message(可选):       附加消息, 用于提供更多上下文.
        timestamp(可选):     状态变化的时间戳

    通俗解释:
        TaskState  = "快递状态码", 例如: 已签收...
        TaskStatus = "快递状态码 + 备注信息 + 更新时间"
            例如: 已签收(2026年7月28日16:59:16, 由[门卫]代收)

3. 知识体系回顾 -> A2A核心概念关系图
    AgentSkill(技能)      ->      描述Agent能做什么
        ↓
    AgentCard(卡片)       ->      描述Agent"是谁, 有什么能力, 怎么联系"
        ↓
    Task(任务)            ->      描述"要做什么"
        |-- Message(消息)     -> 任务中的通信
        |-- TaskStatus(状态)  -> 任务现在进行到哪一步
        |        |-- TaskState(状态枚举)
        |       |-- message(附加消息)
        |       |-- timestamp(时间戳)
        |
        |___Artifact(成果)   -> 任务完成后产出的结果.
"""


# todo 1：导入依赖
# 说明：从 python_a2a 包中导入 TaskStatus 和 TaskState
#       TaskStatus：任务状态对象（包含状态 + 消息 + 时间戳）
#       TaskState：任务状态枚举（定义有哪些状态）
from python_a2a import TaskStatus, TaskState


# todo 2：创建 COMPLETED 状态对象
# 说明：创建一个表示"任务成功完成"的状态对象
#       包含状态枚举和成功消息

# 1. 创建 TaskStatus 实例
#    参数 state=TaskState.COMPLETED：状态为"已完成"
#    参数 message={"info": "任务成功完成"}：附加成功消息（字典格式）
status_completed = TaskStatus(
    state=TaskState.COMPLETED,
    message={"info": "任务成功完成"}
)


# todo 3：创建 FAILED 状态对象
# 说明：创建一个表示"任务失败"的状态对象
#       包含状态枚举和错误信息

# 1. 创建 TaskStatus 实例
#    参数 state=TaskState.FAILED：状态为"失败"
#    参数 message={"error": "无法处理请求"}：附加错误信息（字典格式）
status_failed = TaskStatus(
    state=TaskState.FAILED,
    message={"error": "无法处理请求"}
)


# todo 4：调试输出
# 说明：将 TaskStatus 对象转为字典并打印，便于查看完整结构

# 1. 打印 COMPLETED 状态的字典表示
#    to_dict() 方法将 TaskStatus 序列化为字典，包含 state、message、timestamp
print("完成状态：", status_completed.to_dict())

# 2. 打印 FAILED 状态的字典表示
print("失败状态：", status_failed.to_dict())


