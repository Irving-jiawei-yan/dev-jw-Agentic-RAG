"""
================================================================================
                    A2A 协议核心概念 - AgentNetwork（代理网络）
================================================================================
1. 本节要做什么？
    演示 A2A 协议中 AgentNetwork（代理网络）的概念和用法。
    AgentNetwork 是 A2A 协议中的代理网络管理类，用于集中管理和发现 A2A 兼容代理。
    它简化了多代理协作的复杂度，让你无需手动管理多个客户端连接。

2. 核心概念：AgentNetwork 是什么？
    AgentNetwork 是 A2A 协议中的代理网络管理类，用于集中管理和发现 A2A 兼容代理。
    它维护一个代理列表，支持通过 URL 或客户端实例添加代理，并缓存代理的元数据（如 AgentCard）。

    通俗理解：
        - 你有一个"通讯录"（AgentNetwork），
        - 通讯录里记录了你认识的所有人（Server Agent）的联系方式，
        - 每个人都有"名片"（AgentCard），上面写着他们能做什么，
        - 你需要找谁帮忙时，先翻通讯录，找到合适的人，然后联系他。

    类比：
        - AgentNetwork = 微信通讯录
            - add() = 添加好友                          添加代理
            - get_agent() = 找到某个好友并开始聊天
            - list_agents() = 查看好友列表
            - discover_agents() = 通过群聊自动添加好友

3. AgentNetwork 的核心特性
    | 特性               | 说明                                                     |
    |-------------------|----------------------------------------------------------|
    | 添加代理           | 通过 add() 方法，支持 URL（自动创建 A2AClient）或现有客户端 |
    | 代理元数据缓存     | 自动缓存 AgentCard，便于查询代理能力                       |
    | 发现代理           | 通过 discover_agents() 从 URL 列表自动添加有效代理         |
    | 扩展性             | 支持自定义头信息（headers）和异常处理                     |

4. AgentNetwork 的核心方法
    | 方法               | 说明                                                     |
    |-------------------|----------------------------------------------------------|
    | add(name, url)    | 添加一个代理到网络中，自动获取并缓存其 AgentCard          |
    | get_agent(name)   | 根据名称获取代理的客户端实例，用于发起调用                 |
    | list_agents()     | 列出网络中所有已注册的代理名称                           |
    | discover_agents() | 从一组 URL 中自动发现并添加有效的 A2A 代理                |
    | remove(name)      | 从网络中移除指定代理                                     |

5. 数据流推演（完整的多代理协作流程）
    ① 初始化 AgentNetwork
        network = AgentNetwork(name="MyNetwork")

    ② 添加代理（注册）
        network.add("TicketAgent", "http://127.0.0.1:5010")
        network.add("WeatherAgent", "http://127.0.0.1:5020")

    ③ AgentNetwork 自动获取每个代理的 AgentCard 并缓存
        每个代理的 AgentCard 包含：名称、描述、URL、技能列表等

    ④ Client Agent 查询可用代理
        agents = network.list_agents()  # 返回 ["TicketAgent", "WeatherAgent"]

    ⑤ Client Agent 选择并调用特定代理
        client = network.get_agent("TicketAgent")
        response = client.ask("预订一张从北京到上海的火车票")

    ⑥ 返回结果

    整个过程中，Client Agent 不需要手动管理多个 HTTP 连接，
    不需要手动解析 AgentCard，不需要手动处理序列化/反序列化。
    AgentNetwork 封装了所有底层细节。

6. 与之前所学概念的关联
    | 概念               | 在 AgentNetwork 中的角色                                |
    |-------------------|--------------------------------------------------------|
    | AgentCard         | 被 AgentNetwork 自动获取并缓存，用于能力发现             |
    | AgentSkill        | 被包含在 AgentCard 中，用于细粒度匹配                    |
    | A2AClient         | AgentNetwork 自动创建和管理，用于与 Server Agent 通信   |
    | A2AServer         | 被 AgentNetwork 发现和连接的 Server Agent               |

================================================================================
"""


# todo 1：导入依赖
# 说明：从 python_a2a 包中导入 AgentNetwork 类
#       AgentNetwork 是 A2A 协议中代理网络管理的核心类
from python_a2a import AgentNetwork


# todo 2：创建 AgentNetwork 实例
# 说明：实例化一个 AgentNetwork 对象，用于管理多个代理
#       相当于创建了一个"通讯录"，用来记录所有可用的 Server Agent

# 1. 创建 AgentNetwork 实例
#    参数 name="MyNetwork"：网络名称（可选，用于标识）
network = AgentNetwork(name="MyNetwork")


# todo 3：添加代理到网络
# 说明：通过 add 方法将 Server Agent 注册到网络中
#       AgentNetwork 会自动获取该代理的 AgentCard 并缓存

# 1. 添加票务代理
#    参数1 "TicketAgent"：代理名称（用于后续获取客户端）
#    参数2 "http://127.0.0.1:5010"：代理的 URL 地址
#    注意：AgentNetwork 会自动创建一个 A2AClient 实例来连接该代理
network.add("TicketAgent", "http://127.0.0.1:5010")

# 2. 添加天气代理（示例，需实际部署）
# network.add("WeatherAgent", "http://127.0.0.1:5020")


# todo 4：查询代理信息
# 说明：查看网络中已注册的代理及其 AgentCard 信息

# 1. 打印所有缓存的 AgentCard
#    agent_cards 属性返回一个字典，key 为代理名称，value 为 AgentCard 对象
print(f"agent network-->{network.agent_cards}")
print('*' * 80)

# 2. 列出所有已注册的代理名称
#    list_agents() 方法返回一个包含所有代理名称的列表
agents = network.list_agents()
print(f"网络中已注册的代理: {agents}")


# todo 5：获取代理客户端并调用
# 说明：通过 get_agent 方法获取代理的客户端实例，然后发起调用

# 1. 获取票务代理的客户端
#    get_agent(name) 返回一个 A2AClient 实例，用于与该代理通信
client = network.get_agent("TicketAgent")

# 2. 调用代理的服务
#    ask() 方法发送请求给 Server Agent，并返回响应结果
#    注意：此请求会被 A2A 协议封装为 Task 并发送到 Server Agent
try:
    response = client.ask("预订一张从北京到上海的火车票")
    print(f"响应结果: {response}")
except Exception as e:
    print(f"调用失败: {e}")



"""
================================================================================
补充说明：运行方式与常见问题
================================================================================
3. 常见问题：
   Q: AgentNetwork 和 A2AClient 有什么区别？
   A: AgentNetwork 是"管理多个 A2AClient 的容器"。
      A2AClient 负责与单个 Server Agent 通信，
      AgentNetwork 负责管理多个 A2AClient 的创建、缓存和获取。

   Q: 为什么 add() 之后自动获取了 AgentCard？
   A: AgentNetwork 在添加代理时，会自动向该代理的 URL 发送请求，
      获取其 AgentCard 并缓存，以便后续进行能力发现。

   Q: get_agent() 返回的客户端是否可以复用？
   A: 可以。AgentNetwork 会缓存客户端实例，多次调用 get_agent() 返回同一个客户端。

   Q: 如果代理的 URL 发生变化怎么办？
   A: 可以调用 remove() 移除旧代理，然后用新的 URL 重新 add()。

   Q: discover_agents() 是做什么的？
   A: discover_agents(urls) 方法接收一组 URL，自动尝试连接并添加所有有效的 A2A 代理。
      适用于从服务注册中心动态发现代理的场景。

4. 知识体系回顾（A2A 完整生态）：
    ┌─────────────────────────────────────────────────────────────┐
    │                    A2A 协议生态系统                         │
    ├─────────────────────────────────────────────────────────────┤
    │  AgentSkill     → 描述 Agent "能做什么"（技能标签）          │
    │  AgentCard      → 描述 Agent "是谁、怎么联系"（名片）        │
    │  Task           → 描述 "要做什么"（任务容器）                │
    │  TaskState      → 定义 "处于什么阶段"（状态码）              │
    │  TaskStatus     → 描述 "当前状态详情"（状态+消息+时间戳）     │
    │  A2AServer      → 构建 Server Agent 的基础设施              │
    │  AgentNetwork   → 管理多个 Agent 的网络（通讯录）           │
    └─────────────────────────────────────────────────────────────┘

    AgentNetwork 是整个生态的"客户端侧管理器"，
    让 Client Agent 能够轻松地与多个 Server Agent 协作。
================================================================================
"""