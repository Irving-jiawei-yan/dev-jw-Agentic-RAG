"""
=======================================================================
            A2A 协议核心概念 -> AgentSkill 实践
=======================================================================
1. 本脚本做了什么?
    演示A2A协议中 AgentSKill(智能体技能)的概念 和 用法.
    AgentSkill 是 AgentCard的组成部分, 用于描述 Agent的具体能力.
    这是A2A协议中 "能力发现" 的基础.

2. Agent SKill 到底是什么?
    AgentSKill描述Agent的具体能力或功能模块, 例如: 处理特定任务的技能.
    它是AgentCard的组成部分, 用于 细粒度服务 发现.

    通俗解释:
        - AgentCard = 1个人的'简历', 完整的个人信息
        - AgentSKill = 简历上的1个'技能点', 具体会做什么.

    1个Agent可以有多个AgentSkill, 每个Skill描述1项具体能力.

    例如:
        - 票务 Agent 可能有 'book_ticket'(订票)   和 'cancel_ticket'(退票)
        - 天气 Agent 可能有: get_weather(查天气)...

3. AgentSkill 和 Function Call 对比
    <<对比维度>>            <<Function Call>>               <<AgentSkill>>
      名称字段                  name                           name
      描述字段                  description                    description
      参数定义                  parameters(Json Schema)        input_models/output_models
      作用范围                  单个Agent内部                   Agent之间共享
      用途                     让LLM决定调用哪个功能             让Agent发现其它Agent的能力
      方向                     '向内'描述工具给LLM               '向外'声明能力给其它Agent

4. 完整链路:
    Agent启动 -> 注册AgentCard(含: AgentSkill) -> Client发现 -> 匹配Skill -> 调用...



"""

# todo 1：导入依赖
# 说明：从 python_a2a 包中导入 AgentSkill 类
#       注意：这是 A2A 协议的官方 Python 实现，不是 MCP 的包
from python_a2a import AgentSkill


# todo 2：创建 AgentSkill 实例
# 说明：实例化一个 AgentSkill 对象，描述"预订火车票"这一技能
#       这相当于给 Agent 贴上一个"技能标签"

# 1. 创建技能对象
#    参数详解：
#       name="book_ticket"：技能名称（唯一标识，Client 通过此名称调用）
#       description="预订火车票的技能"：技能描述（帮助其他 Agent 理解该技能用途）
#       examples=["预订从上海到北京的火车票"]：使用示例（帮助其他 Agent 理解调用场景）
#       input_modes=["text/plain"]：输入格式（该技能接受纯文本输入）
#       output_modes=["text/plain"]：输出格式（该技能返回纯文本结果）
ticket_skill = AgentSkill(
    name="book_ticket",
    description="预订火车票的技能",
    examples=["预订从上海到北京的火车票"],
    input_modes=["text/plain"],
    output_modes=["text/plain"]
)


# todo 3：调试输出
# 说明：打印技能对象信息，验证创建结果

# 1. 直接打印 AgentSkill 对象
#    会输出对象的字符串表示，包含所有字段的值
print(ticket_skill)
# 输出示例：
# AgentSkill(name='book_ticket', description='预订火车票的技能', examples=['预订从上海到北京的火车票'], input_modes=['text/plain'], output_modes=['text/plain'])

# 2. 将 AgentSkill 对象转为字典
#    to_dict() 方法将对象序列化为字典，便于 JSON 序列化和网络传输
#    A2A 协议是通过网络通信的，数据必须序列化成 JSON 格式
print(ticket_skill.to_dict())
# 输出示例：
# {'name': 'book_ticket', 'description': '预订火车票的技能', 'examples': ['预订从上海到北京的火车票'], 'input_modes': ['text/plain'], 'output_modes': ['text/plain']}

