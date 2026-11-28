"""
================================================================================
                    A2A 协议核心概念 - AgentNetwork（代理网络）
================================================================================
1. 本节要做什么？
    演示如何使用AIAgentRouter(基于LLM的智能路由器) 在多个 A2A Agent中自动选择
    最匹配的代理来处理用户查询,这个是多代理协作中的"智能决策层"
    它利用大模型的语义理解能力, 自动将用户请求路由 到 合适的 Agent.

2. AIAgentRouter 到底是什么?
    AIAgentRouter是python A2A定义的 router.py类, 使用: LLM智能路由查询到合适代理.
    它分析用户的查询的意图 和 上下文, 从 AgentNetwork中挑选最匹配的Agent.
    通俗理解:
        - 你有1组"专家" -> 多个 Server Agent
        - 用户提出1个问题(查询)
        - 你需要决定吧这个问题分配给哪位专家
        - AIAgentRouter 就是那个"智能调度员", 它能理解问题内容, 然后推荐最合适的专家.

    类别:
        银行客服电话:    你按键选择业务类型(人工路由)
        AIAgentROuter: 你说1句话, 系统自动判断属于哪类业务, 转接对应部门(智能路由)

3. 与 AgentNetwork的关系.
    - AgentNetwork 是"通讯录" -> 所有Agent的注册表
    - AIAgentRouter 是 "智能助理" -> 帮你查找通讯录中谁最适合处理当前问题
    - 两者集合, 构成"智能查询路由"的完整方案.

4. 与 人工路由 的对比
    <<对比维度>>        <<人工路由(手动选择)>>          <<智能路由>>
    路由方式            基于规则(if-elif)或者硬编码      基于LLM语义理解
    扩展性             每新增Agent需要修改路由规则        自动发现新Agent, 无需修改路由代码
    处理模糊输入        困难,需穷举所有可能               可以理解同义词 和 变体
    典型场景           简单,固定数量的Agent              多Agent,动态场景,需理解语义

5. 知识体系回顾: A2A完整生态
    AgentSkill      ->  描述Agent的 '能力标签'
    AgentCard       ->  描述Agent的 '名片'
    AgentNetwork    ->  管理多个Agent的"通讯录"
    AIAgentRouter   ->  基于 LLM 的智能路由器, 智能选择最匹配Agent的'调度员'
    A2AServer       ->  运行 Server Agent 的'基础设置'
    A2AClient       -> Client Agent 和 Server Agent通信的"工具"
    至此, A2A协议的完整生态已覆盖.
        能力声明: AgentSKill
        名片注册: AgentCard
        网络管理: AgentNetwork
        智能路由: AIAgentRouter
        服务端运行: A2AServer
        客户端调用: A2AClient
    AIAgentRouter是这个生态中的"决策大脑", 让多代理协作更加智能 和 自动化.
"""




# todo 1：导入依赖
# 说明：从 python_a2a 包中导入 AIAgentRouter 和 AgentNetwork
#       AIAgentRouter：基于 LLM 的智能路由器
#       AgentNetwork：代理网络管理器（用于提供 Agent 列表）
#       ChatOpenAI：LangChain 的 OpenAPI 兼容 LLM 客户端
#       Config：项目配置文件（读取 API Key 和模型名称）
from python_a2a import AIAgentRouter, AgentNetwork
from langchain_openai import ChatOpenAI
from agent_learn.config import Config


# todo 2：初始化配置
# 说明：从 config.py 读取 API Key、Base URL 和模型名称
conf = Config()


# todo 3：创建 AgentNetwork 并添加代理
# 说明：构建一个包含多个 Server Agent 的网络，供路由器选择

# 1. 创建网络实例
network = AgentNetwork(name="MyNetwork")

# 2. 添加票务代理
#    注意：此 Agent 需实际部署并运行在 http://127.0.0.1:5010
network.add("TicketAgent", "http://127.0.0.1:5010")

# 3. （可选）添加更多代理，演示多 Agent 路由场景
# network.add("WeatherAgent", "http://127.0.0.1:5020")
# network.add("HotelAgent", "http://127.0.0.1:5030")


# todo 4：创建 LLM 客户端
# 说明：使用 ChatOpenAI 作为路由器的 LLM 引擎
#       该 LLM 用于分析查询语义并匹配最合适的 Agent
llm = ChatOpenAI(
    base_url=conf.base_url,
    api_key=conf.api_key,
    model=conf.model_name,
    temperature=0.1          # 低温度，保证路由决策稳定
)


# todo 5：创建智能路由器
# 说明：初始化 AIAgentRouter，传入 LLM 客户端和 AgentNetwork
#       路由器会自动从 network 中获取所有 Agent 的 AgentCard 用于路由决策
router = AIAgentRouter(llm_client=llm, agent_network=network)


# todo 6：执行智能路由
# 说明：调用 route_query() 方法，根据用户查询返回最适合的 Agent

# 1. 执行路由查询
#    参数：用户查询文本
#    返回：(agent_name, confidence) 元组
#        - agent_name: 最匹配的 Agent 名称
#        - confidence: 置信度（0~1 之间的浮点数）
agent_name, confidence = router.route_query("预订票")

# 2. 打印路由结果
print(f"路由结果: Agent = {agent_name}, 置信度 = {confidence}")
