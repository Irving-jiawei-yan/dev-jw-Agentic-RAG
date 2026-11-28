"""
=======================================================================
            A2A 协议核心概念 -> TaskState 任务状态
=======================================================================
1. 本脚本做什么?
    演示A2A协议中 TaskState(任务状态枚举)的概念和用法.
    TaskState定义了任务在整个生命周期中可能处于的各种状态,
    是A2A协议中 '任务与状态管理' 的基础.

2. TaskState到底是什么?
    它是A2A协议中定义的1个枚举类(Enum), 用户描述任务在执行过程中的不同阶段和状态.
    它确保了任务状态的一致性和可读性, 是任务生命周期管理的基础.

    通俗理解:
        - 你在淘宝上买东西, 订单的状态有: 待付款, 待发货, 运输中, 已签收...
        - TaskState 就是Agent任务的'订单状态', 用来跟踪任务发展.
    例如:  如下单词要大写形式, 我写成小写形式是: 为了 简单.
        submitted(已提交) -> watting(等待中) -> completed(已完成)
        或
        submitted(已提交) -> input_required(需补充信息) -> submitted ->  completed(已完成)
        或
        submitted(已提交) -> failed(失败) 或者 canceled(取消)


"""

# todo 1：导入依赖
# 说明：从 python_a2a 包中导入 TaskState 枚举类
#       TaskState 定义了任务的所有可能状态
from python_a2a import TaskState


# todo 2：状态比较示例
# 说明：演示如何比较任务状态

# 1. 直接比较状态值（注意：这里比较的是枚举成员本身）
#    TaskState.COMPLETED 是一个枚举成员，与字符串 "completed" 比较返回 False
#    因为枚举成员不等于其字符串值，除非使用了 .value
if TaskState.COMPLETED == "completed":
    print("任务完成")
else:
    print("TaskState.COMPLETED 不等于 'completed'，需要访问 .value 属性")

# 2. 正确的比较方式：使用 .value 获取字符串值
if TaskState.COMPLETED.value == "completed":
    print("任务完成（通过 .value 比较）")


# todo 3：创建状态变量并打印
# 说明：演示如何获取状态的字符串值和枚举对象本身

# 1. 创建一个状态变量
state = TaskState.SUBMITTED

# 2. 打印状态的字符串值（用于序列化或日志）
print("转换后的状态值：", state.value)   # 输出：submitted

# 3. 直接打印状态枚举对象（用于代码中的类型安全引用）
print(state)                             # 输出：TaskState.SUBMITTED

