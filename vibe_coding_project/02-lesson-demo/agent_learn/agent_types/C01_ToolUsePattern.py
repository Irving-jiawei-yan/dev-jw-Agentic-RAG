"""
=======================================================================================
                        Agent 工具使用模式 -> Tool Use Pattern
=======================================================================================
1. 该脚本做什么?
    演示Agent基础的"工具使用模式" -> Agent根据用户输入, 自动决策是否调用工具以及调用哪个工具.
    这是五种 Agentic模式中最基础的一种, 也是其它模式的基础.

2. 思路步骤
    1. 创建大语言模型实例(LLM对象), 配置API参数.
    2. 定义可调用的工具函数 -> 例如: 乘法运算, 天气查询
    3. 构建提示模板, 指导Agent何时以及如何调用工具.
    4. 创建工具调用Agent, 使其具备自动判断工具使用的能力.
    5. 创建Agent执行器, 负责协调Agent和工具之间的交互
    6. 实现通用执行函数, 用于观察Agent并展示结果.

3. 与 ReAct模式的区别
    <<对比维度>>                <<Tool Use(本脚本)>>           <<ReAct(稍后学)>>
    推理方式                    一次性决策调用哪些工具             多轮"思考 -> 行动 -> 观察"循环
    调用次数                    单次或并行调用                    可多次串行调用
    适用场景                    简单直接的任务                    需要多步推理的复杂任务

4. 数据流推演
    用户输入: "北京今天的天气怎么样?""
        ↓
    Agent分析意图: "查询天气"
        ↓
    生成 tool_call: {"name": "search_weather", "args": {"city":"北京"}}
        ↓
    AgentExecutor执行工具 -> 返回: "北京今天风和日丽, 晴空万里..."
        ↓
    Agent 将结果整理为自然语言回答
        ↓
    用户看到最终回答
"""




# todo 1：导入依赖
# 说明：引入 LangChain 核心组件和项目配置

from langchain_core.prompts import ChatPromptTemplate  # 1. 提示模板，用于格式化输入
from langchain_openai import ChatOpenAI                # 2. LLM 模型（兼容 OpenAI 接口）
from langchain_core.tools import tool                  # 3. 工具装饰器，将函数转为工具
from langchain.agents import AgentExecutor, create_tool_calling_agent  # 4. Agent 执行器和创建函数
from agent_learn.config import Config                  # 5. 项目配置


# todo 2：初始化配置和模型
# 说明：从 config.py 读取 API 配置，创建 LLM 实例

conf = Config()

llm = ChatOpenAI(
    base_url=conf.base_url,       # 1. API 地址
    api_key=conf.api_key,         # 2. API 密钥
    model=conf.model_name,        # 3. 模型名称
    temperature=0.1               # 4. 低温度保证回答确定性
)


# todo 3：定义工具
# 说明：使用 @tool 装饰器将普通函数转为 LangChain 工具
#       工具的描述（docstring）会被 LLM 读取，用于决策调用

@tool
def multiply(a: int, b: int) -> int:
    """用于计算两个整数的乘积。"""     # 1. 描述：LLM 根据此判断何时调用
    print(f"正在执行乘法: {a} * {b}")  # 2. 打印日志，便于调试
    return a * b                      # 3. 返回计算结果


@tool
def search_weather(city: str) -> str:
    """用于查询指定城市的实时天气。"""  # 1. 描述：LLM 根据此判断何时调用
    print(f"正在查询天气: {city}")      # 2. 打印日志

    # 3. 模拟天气查询（实际项目可替换为真实 API 调用）
    if "北京" in city:
        return "北京今天是晴天，气温25摄氏度。"
    elif "上海" in city:
        return "上海今天是阴天，有小雨，气温22摄氏度。"
    else:
        return f"抱歉，我没有'{city}'的天气信息。"


# 将工具放入列表，供 Agent 使用
tools = [multiply, search_weather]


# todo 4：创建提示模板
# 说明：定义 Agent 的系统角色、用户输入占位符和中间步骤占位符

tool_use_prompt = ChatPromptTemplate.from_messages([
    # 1. system：设定 Agent 的角色和规则
    ("system", "你是一个强大的AI助手，可以访问和使用各种工具来回答问题。请根据用户的问题，决定是否需要调用工具。当需要调用工具时，请使用正确的JSON格式。"),

    # 2. user：用户输入占位符
    ("user", "{input}"),

    # 3. placeholder：Agent 的思考过程和工具调用历史
    #    这个占位符用于保存 Agent 的中间步骤，是 ReAct 循环的基础
    ("placeholder", "{agent_scratchpad}")
])


# todo 5：创建 Agent
# 说明：使用 create_tool_calling_agent 创建工具调用型 Agent

tool_calling_agent = create_tool_calling_agent(
    llm,      # 1. 大模型实例
    tools,    # 2. 可用工具列表
    tool_use_prompt  # 3. 提示模板
)


# todo 6：创建 Agent 执行器
# 说明：AgentExecutor 负责协调 Agent 和工具之间的交互
#       verbose=True 可打印详细的执行过程

tool_use_executor = AgentExecutor(
    agent=tool_calling_agent,  # 1. Agent 实例
    tools=tools,               # 2. 可用工具列表
    verbose=True               # 3. 开启详细日志，便于调试
)


# todo 7：通用执行函数
# 说明：封装 Agent 调用逻辑，方便多次测试不同查询

def run_agent_and_print(agent_executor, query):
    """
    通用函数：运行 Agent 并打印结果

    参数：
        agent_executor: Agent 执行器实例
        query: 用户查询字符串
    """
    print(f"--- 运行Agent，查询: {query} ---")

    # 1. 调用 Agent 执行查询
    response = agent_executor.invoke({"input": query})

    # 2. 打印响应结果
    print(f"\n--- Agent响应: ---")
    print(response.get("output", "没有找到输出。"))
    print("-" * 30 + "\n")


# todo 8：程序入口
if __name__ == "__main__":
    # 1. 测试1：天气查询
    run_agent_and_print(tool_use_executor, "上海今天的天气怎么样？")

    # 2. 测试2：复合查询（乘法 + 天气）
    #    Agent 会识别出需要调用两个工具：multiply 和 search_weather
    run_agent_and_print(tool_use_executor, "30乘以5等于多少？ 上海天气怎么样")