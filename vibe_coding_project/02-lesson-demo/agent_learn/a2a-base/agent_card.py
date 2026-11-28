"""
=======================================================================
            A2A 协议核心概念 -> AgentCard 代理卡片
=======================================================================
1. 本脚本做了什么?
    演示A2A协议中 AgentCard(代理卡片)的概念和用法.
    AgentCard是 ServerAgent的"身份证" 或者 "名片", 用于代理发现 和 服务注册.
    这是A2A协议中 能力发现 的核心数据结构.

2. AgentCard是什么?
    它是A2A协议中Agent的元数据描述卡片, 用于代理发现和服务注册.
    它包含代理的名称, 功能描述, 服务地址, 技能清单, 能力配置...
    例如:
        你在招聘网站上看到的"候选人简历" -> 就是1个 AgentCard
        简历上的"熟悉Python编程,,,"   -> 就是多个 AgentSkill

3. AgentCard 在 A2A流程中的位置:
    1. Agent启动时 -> 创建AgentCard(包含自己的所有信息)
    2. Agent注册时 -> 将AgentCard发布到 Service Directory(服务目录)
    3. Client Agent 查询时 -> 从 Service Directory 中获取所有 AgentCard
    4. Client Agent 筛选时 -> 根据 AgentCard中的AgentSkill 匹配合适的 Server Agent
    5. Client Agent 调用时 -> 使用AgentCard 中的URL地址发起请求.了

"""

# todo 1：导入依赖
# 说明：从 python_a2a 包中导入 AgentCard 和 AgentSkill 类
#       AgentCard：Agent 的元数据描述卡片
#       AgentSkill：Agent 的具体能力标签
from python_a2a import AgentCard, AgentSkill


# todo 2：创建 AgentSkill（技能）
# 说明：先创建 Agent 的具体技能，然后将技能添加到 AgentCard 中
#       这就像写简历时，先写好"技能清单"，再填入"个人信息表"

ticket_skill = AgentSkill(
    name="book_ticket",                              # 1. 技能名称（唯一标识）
    description="预订火车票的技能",                   # 2. 技能描述（告诉别人这个技能是干嘛的）
    examples=["预订从上海到北京的火车票"],            # 3. 使用示例（帮助理解调用场景）
    input_modes=["text/plain"],                      # 4. 输入格式（接受纯文本）
    output_modes=["text/plain"]                      # 5. 输出格式（返回纯文本）
)


# todo 3：创建 AgentCard（代理卡片）
# 说明：将 Agent 的完整信息封装成 AgentCard
#       这是 Server Agent 的"身份证"，Client Agent 通过它来了解 Server Agent

agent_card = AgentCard(
    name="TicketAgent",                              # 1. Agent 名称（标识这个 Agent）
    description="一个可以预订票务的代理",             # 2. Agent 功能描述（概括介绍）
    url="http://127.0.0.1:5009",                     # 3. 服务地址（Client 通过此 URL 调用）
    version="1.0.0",                                 # 4. 版本号（用于版本管理）
    skills=[ticket_skill],                           # 5. 技能列表（包含该 Agent 的所有技能）
    capabilities={"streaming": True}                 # 6. 能力配置（如支持流式传输）
)


# todo 4：调试输出
# 说明：打印 AgentCard 信息，验证创建结果

# 1. 直接打印 AgentCard 对象
#    输出对象的字符串表示，包含所有字段的值
print(agent_card)

# 2. 将 AgentCard 对象转为字典
#    to_dict() 方法将对象序列化为字典，便于 JSON 序列化和网络传输
#    这是 A2A 协议网络通信的基础——所有数据都需要序列化后传输
print(agent_card.to_dict())

