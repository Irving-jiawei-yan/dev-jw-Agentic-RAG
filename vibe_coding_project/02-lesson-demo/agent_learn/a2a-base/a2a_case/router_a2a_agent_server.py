"""
============================================================================
                A2A实战案例 -> LLM路由代理服务器
============================================================================
1. 当前脚本要做什么?
    创建1个基于LLM的A2A路由代理服务器 -> router_a2a_agent_server
    监听端口5555, 使用 LLM进行意图识别和路由决策.

    这是A2A实战案例的核心组件, 它通过LangChain将LLM包装为A2A服务器,
    实现智能路由功能, 将用户查询路由到合适的专家Agent(天气 / 票务)

2. 在A2A实战案例中的位置:  A2A实战案例架构(4个脚本)

                        router_a2a_agent_server.py
                        基于LLM的路由服务器, 监听端口: 5555
                                    ↓
                                    ↓
                                    ↓
  WeatherAgentServer(5008) <---> 主控协调器 <---> TicketAgentServer(5009)
    天气查询专家                    main.py           票务预定专家


3. 本文件是A2A之战案例的"路由决策层", 负责:
    - 接收用户查询
    - 使用LLM分析查询意图
    - 智能路由到最合适的Agent

4. 核心概念: to_a2a_server
    to_a2a_server 是 python_a2a.langchain 提供的核心函数.
    它可以将1个 LangChain的LLM实例 直接转换为 A2A服务器.
    工作原理:
        - 将LLM包装为 A2AServer子类
        - 自动生成 AgentCard(从LLM的模型名称等信息)
        - 在handle_task 中 自动使用LLM处理任务
        - 返回LLM的生成结果作为 Artifacts
    这样就极大简化了将LLM集成到A2A生态的复杂度.
"""

# todo 1：导入依赖
# 说明：导入 LangChain 的 ChatOpenAI、A2A 运行函数、LangChain 转 A2A 工具
#       以及项目配置和异步库
from langchain_openai import ChatOpenAI          # 1. LangChain 的 OpenAPI 兼容 LLM
from python_a2a import run_server                # 2. A2A 服务器运行函数
from python_a2a.langchain import to_a2a_server  # 3. 将 LangChain LLM 转换为 A2A 服务器
import asyncio                                   # 4. 异步运行支持
from agent_learn.config import Config            # 5. 项目配置


# todo 2：初始化配置
# 说明：从 config.py 读取 API Key、Base URL 和模型名称
conf = Config()


# todo 3：异步主函数
# 说明：创建 LLM 实例，转换为 A2A 服务器，并启动服务
async def main():
    """
    异步主函数
    流程：
        ① 创建 LangChain LLM 实例（ChatOpenAI）
        ② 使用 to_a2a_server 将 LLM 转换为 A2A 服务器
        ③ 打印 AgentCard（服务器名片）
        ④ 启动 A2A 服务（监听端口 5555）
    """

    # 3.1 创建 LangChain LLM 实例
    #    使用与之前相同的配置，确保一致性
    llm = ChatOpenAI(
        base_url=conf.base_url,       # API 地址
        api_key=conf.api_key,         # API 密钥
        model=conf.model_name,        # 模型名称
        temperature=0.1,              # 低温度保证确定性
        streaming=True                # 启用流式输出（提升响应速度感知）
    )

    # 3.2 将 LLM 转换为 A2A 服务器
    #    to_a2a_server 自动完成：
    #       - 创建 AgentCard（从 LLM 信息自动生成）
    #       - 实现 handle_task（使用 LLM 处理任务）
    #       - 配置路由（自动注册 A2A 端点）
    llm_server = to_a2a_server(llm)

    # 3.3 打印 AgentCard 信息
    #    可以看到自动生成的服务器名称、描述、技能等信息
    print(llm_server.agent_card)

    # 3.4 启动 A2A 服务器
    #    参数说明：
    #       llm_server：A2AServer 实例
    #       port=5555：监听端口
    run_server(llm_server, port=5555)


# todo 4：程序入口
if __name__ == '__main__':
    # 使用 asyncio.run() 运行异步主函数
    asyncio.run(main())


"""
================================================================================
补充说明：运行方式与常见问题
================================================================================
1. 运行命令：
   python -m agent_learn.A2A_base.a2a_case.router_A2Aagent_Server

2. 预期输出（启动时）：
   AgentCard(
       name='LangChainLLM',
       description='A2A server from LangChain LLM',
       url='http://127.0.0.1:5555',
       skills=[...],
       ...
   )
   * Running on http://127.0.0.1:5555 (Press CTRL+C to quit)

3. 测试客户端：
   可以使用 A2AClient 发送请求：
   from python_a2a import A2AClient
   client = A2AClient("http://127.0.0.1:5555")
   result = client.ask("帮我查一下北京天气")
   print(result)   # LLM 生成的响应

4. 常见问题：
   Q: to_a2a_server 自动生成了什么样的 AgentCard？
   A: 包含 name='LangChainLLM', description='A2A server from LangChain LLM',
      自动从 LLM 的模型名称和参数生成技能描述。

   Q: 路由服务器如何实现路由决策？
   A: LLM 直接处理用户查询，生成的响应中包含路由建议（如"建议调用 WeatherAgent"）。
      主控协调器可解析该响应并执行实际路由。

   Q: 为什么使用 streaming=True？
   A: 启用流式输出可以让 LLM 的响应逐步返回，提升用户体验，减少等待时间。

   Q: 这个路由服务器可以替代传统的 if-else 路由吗？
   A: 可以！相比硬编码规则，LLM 驱动路由更灵活，能处理更多样化的用户输入，
      且新增路由逻辑无需修改代码，只需更新 LLM 的 Prompt。

5. 与完整案例的关系：
   本文件是 A2A 实战案例的“路由决策层”。
   完整案例包含：
       - router_A2Aagent_Server.py（本文件）：LLM 路由服务器
       - weather_agent.py：天气查询专家 Agent
       - ticket_agent.py：票务预订专家 Agent
       - main.py：主控协调器，整合所有组件

   通过这四个脚本，实现了一个完整的基于 A2A 协议的旅行助手系统。

================================================================================
"""