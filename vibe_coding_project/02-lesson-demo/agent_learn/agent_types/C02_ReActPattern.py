"""
=======================================================================================
                        Agent ReAct模式 -> ReAct Pattern
=======================================================================================
1. 该脚本做什么?
    演示Agent的ReAct(Reason + Act)模式 -> Agent通过多轮"思考 -> 行动 -> 观察"循环,
    逐步推理并执行任务, 这是五种 Agentic模式中的 核心循环, 也是构建复杂Agent的基础.

2. 思路步骤
    1. 创建大语言模型实例(LLM对象), 配置API参数.
    2. 定义可调用的工具函数 -> 例如: 乘法运算, 天气查询
    3. 构建ReAct风格的提示模板, 引导Agent进行推理和行动.
    4. 创建ReAct Agent, 使其具备 推理 和 行动交替进行的能力.
    5. 创建Agent执行器, 负责执行 推理 和 工具调用过程.
    6. 测试Agent对不同类型问题的处理能力.

3. 核心要点
    1. ReAct模式将推理(Reason) 和 行动(Act)交替运行, 每一步都有明确的思考过程.
    2. ReAct通过 Thought -> Action -> Observation 循环逐步推进任务.
    3. 支持多步骤推理, 适合需要多步计算的复杂任务.
    4. 自定义Prompt模板, 精确控制Agent的输出格式.

4. 数据流推荐 -> 以"100乘以25等于多少？ 上海的天气如何？"为例
    用户输入: "100乘以25等于多少？ 上海的天气如何？"
        ↓
    Thought: 需要先计算惩罚, 再查询天气
    Action: multiply
    Action Input: "100, 25"
        ↓
    Observation: 2500(工具返回结果)
        ↓
        ↓
    Thought: 乘法完成, 现在查询天气
    Action: search_weather
    Action Input: "上海"
        ↓
    Observation: 上海今天是阴天，有小雨，气温22摄氏度。
        ↓
        ↓
    Thought: 所有任务完成.
    Final Answer: "100乘以25等于2500；上海今天是阴天，有小雨，气温22摄氏度。"
        ↓
    用户看到最终回答
"""


# todo 1：导入依赖
# 说明：引入 LangChain 核心组件和项目配置

from langchain_openai import ChatOpenAI              # 1. LLM 模型
from langchain_core.tools import tool                # 2. 工具装饰器
from langchain_core.prompts import ChatPromptTemplate # 3. 提示模板
from langchain.agents import AgentExecutor, create_react_agent  # 4. ReAct Agent 创建函数
from agent_learn.config import Config                # 5. 项目配置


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
# 说明：定义两个工具，注意 multiply 的参数类型为字符串（ReAct 模式下更灵活）

@tool
def multiply(numbers_str: str) -> int:
    """
    用于计算两个整数的乘积。

    参数:
        numbers_str (str): 包含两个整数的字符串，用逗号分隔，例如："100,25"。
    返回:
        int: 两个整数的乘积。
    """
    print(f"正在执行乘法: {numbers_str}")
    try:
        # 1. 解析输入的字符串，提取两个整数
        a_str, b_str = numbers_str.split(',')
        a = int(a_str.strip())
        b = int(b_str.strip())
        return a * b
    except ValueError:
        # 2. 如果格式错误，返回错误提示（让 Agent 能自我修正）
        return "输入的格式不正确，请确保是两个用逗号分隔的整数，例如：'100,25'"


@tool
def search_weather(city: str) -> str:
    """用于查询指定城市的实时天气。"""
    print(f"正在查询天气: {city}")
    # 模拟天气数据（实际项目可替换为真实 API 调用）
    if "北京" in city:
        return "北京今天是晴天，气温25摄氏度。"
    elif "上海" in city:
        return "上海今天是阴天，有小雨，气温22摄氏度。"
    else:
        return f"抱歉，我没有'{city}'的天气信息。"


# 将工具列表放入变量
tools = [multiply, search_weather]


# todo 4：自定义 ReAct 风格的 Prompt
# 说明：通过明确的格式要求，强制 Agent 展示推理过程

react_prompt_template = """
你是一个有用的 AI 助手，可以访问以下工具：

{tools}

请根据用户输入一步步推理，并按以下规则操作：
1. 每次输出只能包含一个动作（Action 和 Action Input）或一个最终答案（Final Answer）。
2. 如果用户输入包含多个任务，依次处理每个任务，不要一次性输出所有步骤。
3. 每次行动前，说明你的思考（Thought），并选择合适的工具或直接给出最终答案。
4. 如果需要使用工具，格式必须为：
   Thought: [你的思考]
   Action: [工具名称]
   Action Input: [工具的输入参数，例如对于multiply工具，使用'100,25'格式]
5. 如果可以直接回答或所有任务都完成，格式为：
   Thought: [你的思考]
   Final Answer: [最终答案]

可用的工具名称有: {tool_names}

用户输入: {input}
{agent_scratchpad}
"""

# 从模板创建 ChatPromptTemplate
react_prompt = ChatPromptTemplate.from_template(react_prompt_template)


# todo 5：创建 ReAct 风格的 Agent
# 说明：使用 create_react_agent 创建 ReAct Agent

react_agent = create_react_agent(
    llm,          # 1. 大模型实例
    tools,        # 2. 工具列表
    react_prompt  # 3. ReAct 提示模板
)


# todo 6：创建 Agent 执行器
# 说明：AgentExecutor 负责协调 ReAct 循环

react_executor = AgentExecutor(
    agent=react_agent,              # 1. Agent 实例
    tools=tools,                    # 2. 工具列表
    verbose=True,                   # 3. 开启详细日志，显示 Thought/Action/Observation
    handle_parsing_errors=True      # 4. 自动处理格式错误，重试解析
)


# todo 7：测试入口
# 说明：运行三个测试用例，展示 ReAct 模式的多轮推理能力

if __name__ == "__main__":
    # 测试用例1：单一天气查询（简单任务）
    print("--- 运行Agent，查询: 上海今天的天气怎么样？ ---")
    response_weather = react_executor.invoke({"input": "上海今天的天气怎么样？"})
    print(f"\n--- Agent响应: ---")
    print(response_weather.get("output", "没有找到输出。"))
    print("♥️" * 30 + "\n")

    # 测试用例2：单一数学计算（简单任务）
    print("--- 运行Agent，查询: 100乘以25等于多少？ ---")
    response_math = react_executor.invoke({"input": "100乘以25等于多少？"})
    print(f"\n--- Agent响应: ---")
    print(response_math.get("output", "没有找到输出。"))
    print("♥️" * 30 + "\n")

    # 测试用例3：复合任务（需要多步推理）
    print("--- 运行Agent，查询: 100乘以25等于多少？ 上海的天气如何？ ---")
    response_multi = react_executor.invoke({"input": "100乘以25等于多少？ 上海的天气如何？"})
    print(f"\n--- Agent响应: ---")
    print(response_multi.get("output", "没有找到输出。"))
    print("♥️" * 30 + "\n")