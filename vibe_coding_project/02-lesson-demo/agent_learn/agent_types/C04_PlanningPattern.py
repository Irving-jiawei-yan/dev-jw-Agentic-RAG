"""
需求：实现规划模式，将复杂任务分解为简单可执行的子任务
思路步骤：
    1. 创建大语言模型实例，配置API参数
    2. 定义可调用的工具函数（如乘法运算、天气查询等）
    3. 构建规划器，将复杂任务分解为简单子任务列表
    4. 构建执行器，使用ReAct模式逐个执行子任务
    5. 实现完整规划执行流程，包括任务分解和顺序执行
    6. 测试规划模式对复杂任务的处理能力

Planner 与 ReAct 调用关系示意图：

  +-------------+
  |  用户输入    |  "请先计算 50*60，然后告诉我上海的天气"
  +------+------+
         |
         v
  +------+------+
  |   Planner   |  planner_chain = planner_prompt | llm | StrOutputParser()
  |  (规划器)    |  职责：将复杂任务分解为多个子任务
  +------+------+
         |
         |  输出任务列表（纯文本）
         |  - 计算50乘以60
         |  - 查询上海的天气
         v
  +----------------------------------+
  |        任务列表 (for 循环)        |
  |  tasks = [task.strip() for ...]   |
  +----------------------------------+
         |
         |  遍历每个子任务
         v
  +------+------+          +------------------+
  |    ReAct    |<-------- |  工具列表 tools   |
  |  (执行器)    |          |                  |
  | executor_   |          | - multiply()     |
  |  executor   |--------->| - search_weather()|
  +------+------+          +------------------+
         |
         |  Thought -> Action -> Observation -> ... -> Final Answer
         v
    返回该子任务的执行结果

完整调用流程：
  用户输入
    -> Planner 分解任务
      -> 生成任务列表
        -> for 循环遍历每个子任务
          -> ReAct Executor 执行单个子任务（内部通过 Thought-Action-Observation 循环选择并调用工具）
            -> 输出结果
          -> 继续下一个子任务...
        -> 所有任务完成




=======================================================================================
                        Agent 规划模式 -> Planning Pattern
=======================================================================================
1. 该脚本做什么?
    演示Agent的规划模式 -> Agent先将复杂任务分解为一系列子任务, 再逐一执行.
    这是五种Agentic模式中的"宏观规划环节", 适合处理: 需要多步骤完整的复杂任务.

2. 核心要点
    1. 规划模式 = Planner(规划器) + Executor(执行者)分离
    2. Planner 负责将复杂任务拆解为可执行的子任务列表.
    3. Executor 负责逐一执行每个子任务(当前案例我们用的是 ReAct Agent)
    4. 适合"先规划, 后执行"的场景, 例如: 旅游规划, 项目开发等...

3. 与ReAct模式对比
    <<对比维度>>            <<ReAct模式>>         <<规划模式>>
    任务处理方式              边想边做,动态决策      先规划全局, 再按序执行.
    子任务可见性              不可见(内部循环)       可见(规划器输出任务列表)
    适用场景                 单步或简单多步任务      多步骤复杂任务
    核心组件                 单个Agentic           Planner + Executor 分离

"""

# todo 1：导入依赖
# 说明：引入 LLM、工具、提示模板、输出解析器和 Agent 组件

from langchain_openai import ChatOpenAI              # 1. LLM 模型
from langchain_core.tools import tool                # 2. 工具装饰器
from langchain_core.prompts import ChatPromptTemplate # 3. 提示模板
from langchain_core.output_parsers import StrOutputParser  # 4. 字符串解析器
from langchain.agents import AgentExecutor, create_react_agent  # 5. ReAct Agent
from agent_learn.config import Config                # 6. 项目配置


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
# 说明：定义两个工具，供执行器（Executor）调用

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
        a_str, b_str = numbers_str.split(',')
        a = int(a_str.strip())
        b = int(b_str.strip())
        return a * b
    except ValueError:
        return "输入的格式不正确，请确保是两个用逗号分隔的整数，例如：'100,25'"


@tool
def search_weather(city: str) -> str:
    """用于查询指定城市的实时天气。"""
    print(f"正在查询天气: {city}")
    if "北京" in city:
        return "北京今天是晴天，气温25摄氏度。"
    elif "上海" in city:
        return "上海今天是阴天，有小雨，气温22摄氏度。"
    else:
        return f"抱歉，我没有'{city}'的天气信息。"


# 将工具列表放入变量
tools = [multiply, search_weather]


# todo 4：定义规划器（Planner）
# 说明：规划器负责将复杂任务分解为子任务列表

# 1. 规划器 Prompt
#    输入：用户任务 → 输出：任务列表（每行一个任务）
planner_prompt = ChatPromptTemplate.from_template(
    """你是一个任务规划师，你的工作是将用户提出的一个复杂任务分解成一系列清晰、可执行的步骤。
你的输出应该是一个简单的任务列表，每行一个任务。

例子:
用户任务: "请先查上海的天气，然后计算20乘以30。"
任务列表:
- 查找上海的天气
- 计算20乘以30的结果

用户任务: {user_input}
任务列表:
"""
)

# 2. 规划器 Chain（仅生成文本，不调用工具）
planner_chain = planner_prompt | llm | StrOutputParser()


# todo 5：定义执行器（Executor）
# 说明：执行器使用 ReAct Agent，负责逐一执行规划器生成的子任务

# 1. 执行器 Prompt（简化版 ReAct）
executor_react_prompt_template = """你是一个专业的工具执行者，可以访问以下工具：

{tools}

根据你的思考（Thought）决定下一步的行动（Action）。你的行动必须遵循以下格式：
Thought: 我需要思考如何完成任务。
Action: [工具名称]
Action Input: [工具的输入参数，对于multiply工具，请使用'100,25'这样的格式]

可用的工具名称有: {tool_names}

当你获取了所有必要信息并可以给出最终答案时，请以以下格式结束：
Thought: 我已经有了最终答案。
Final Answer: [最终答案]

请执行以下任务：
{input}
{agent_scratchpad}
"""

# 2. 创建执行器的 Prompt 模板
executor_prompt = ChatPromptTemplate.from_template(executor_react_prompt_template)

# 3. 创建执行器 Agent（ReAct Agent）
executor_agent = create_react_agent(llm, tools, executor_prompt)

# 4. 创建执行器 AgentExecutor
executor_executor = AgentExecutor(
    agent=executor_agent,
    tools=tools,
    verbose=True,                  # 打印详细执行日志
    handle_parsing_errors=True     # 自动处理格式错误
)


# todo 6：规划模式工作流
# 说明：将规划器和执行器串联，形成完整的规划模式

def execute_planning_pattern(query: str):
    """
    规划模式工作流：规划器分解任务 → 执行器逐一执行

    参数：
        query: 用户输入的复杂任务
    """
    print("--- 启动规划模式 ---")

    # 1. 规划器：分解任务
    print("\n规划器正在分解任务...")
    plan = planner_chain.invoke({"user_input": query})

    # 2. 解析任务列表（按行分割，过滤空行）
    tasks = [task.strip() for task in plan.split('\n') if task.strip()]
    print("规划器生成的任务列表:")
    for i, task in enumerate(tasks):
        print(f"  {i + 1}. {task}")

    # 3. 执行器：逐一执行每个任务
    print("\n执行者正在逐一执行任务...")
    for i, task in enumerate(tasks):
        print(f"\n--- 执行任务 {i + 1}: {task} ---")
        executor_executor.invoke({"input": task})

    # 4. 所有任务完成
    print("\n--- 所有任务执行完毕！---")


# todo 7：程序入口
if __name__ == "__main__":
    test_query = "请先计算 50 乘以 60 的结果，然后告诉我上海的天气怎么样？"
    execute_planning_pattern(test_query)

