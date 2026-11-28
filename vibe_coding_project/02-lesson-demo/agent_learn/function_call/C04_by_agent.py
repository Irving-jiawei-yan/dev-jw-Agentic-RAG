"""
1. 学习目标 -> Agent调用Tool(智能体入门) 和 前面的 Function Call有什么区别?
    前边C01 ~ C03 我们手动完成了"两轮调用", 第1次拿工具指令, 第2次拿最终回答.
    这种方式虽然直观, 但每次都要写重复的模板代码.

    C04引入了Agent(智能体), 它把这两轮调用 + 工具执行 + 结果处理全部封装起来了.
    我们只需要:
        1. 定义工具 @tool
        2. 初始化模型
        3. 调用 initialize_agent() 创建Agent智能体
        4. 直接 agent.invoke(query) 就能得到最终答案.

    一句话总结: Agent就是"高配版"的Function Call, 它自动处理了对话历史, 工具调用, 结果反馈.


2. Agent是什么?
    Agent = 大模型 + 任务规划(Planning) + 工具执行(Tool & Action) + 记忆(Memory)
    通俗理解:
        大模型:   Agent的大脑, 负责: 理解和推理.
        任务规划: Agent能拆解复杂任务, 例如: 帮我规划旅行, 决定先做什么, 后做什么.
        工具执行: Agent通过Function Call调用外部工具, 例如: 查天气, 查票务.
        记忆:    Agent能记住之前的对话, 支持多轮交互.

    在LangChain中, Agent自动完成以下循环:
        用户提问 -> Agent思考 -> 决定调用工具 -> 执行工具 -> 观察结果 -> 再次思考 ... -> 最终回答
    我们不需要手动处理 tool_calls 和 ToolMessage, Agent内部帮我们做了.


3. 数据流推演 -> Agent内部自动完成了哪些事儿?
    用户输入:  "2 + 1等于多少?"
            ↓
            ↓   Agent内部: 第1步: 思考
         模型分析: 需要计算加法, 可以调用 add 工具
            ↓
            ↓   Agent内部: 第2步: 行动
         自动生成 tool_calls, 执行 add(2, 1) -> 得到 3
            ↓
            ↓  Agent内部: 第3步: 观察
         把执行结果 3 放回对话中
            ↓
            ↓  Agent内部: 第4步: 最终回答
         模型根据结果生成自然语言: "2+1等于3"
            ↓
            ↓  返回给用户
    result["output"] = "2+1等于3"

    整个流程由Agent自动完成, 我们只调用了1次 agent.invoke() 函数
    对比手动方式, 我们少了:
        手动检查 tool_calls
        手动遍历执行工具
        手动第2次调用模型
        手动组装 ToolMessage


4. 总结: 什么时候用Agent, 什么时候手动调用?
    如果是: 简单单步工具调用(例如: 计算器),   推荐: 手动Function Call,   因为: 更轻量, 无额外开销.
    如果是: 需要精细控制每个环节,            推荐: 手动Function Call,   因为: 完全可控, 没有黑盒.
    如果是: 需要多步推理(例如:先查天气再推荐), 推荐: Agent方式,           因为: Agent自动规划步骤, 串联多个工具.
    如果是: 需要多轮对话并记住上下文,         推荐: Agent方式,           因为: Agent自动记忆, 无需手动管理上下文 -> Agent内置记忆机制.
    如果是: 快速原型开发,                   推荐: Agent方式,           因为: 代码最简洁, 专注业务逻辑.
"""



from langchain.agents import initialize_agent, AgentType
from langchain_openai import ChatOpenAI
from langchain_core.tools import tool

from agent_learn.config import Config

conf = Config()


# todo: 第一步：定义工具函数
@tool
def add(a: int, b: int) -> int:
    """
    将数字a与数字b相加
    Args:
        a: 第一个数字
        b: 第二个数字
    """
    return a + b

@tool
def multiply(a: int, b: int) -> int:
    """
    将数字a与数字b相乘
    Args:
        a: 第一个数字
        b: 第二个数字
    """
    return a * b

# 加载工具
tools = [add, multiply]

# todo: 第二步：初始化模型
llm = ChatOpenAI(base_url=conf.base_url,
                 api_key=conf.api_key,
                 model=conf.model_name,
                 temperature=0.1)

# todo: 第三步：创建Agent
agent = initialize_agent(
    # 工具
    tools
    # 大模型
    , llm
    # 对话型（有角色）-零样本-基于REACT的Agent类型
    # REACT包含短期记忆：上一轮循环的结果给到下一轮
    , AgentType.STRUCTURED_CHAT_ZERO_SHOT_REACT_DESCRIPTION
    # 打印详情
    , verbose=True
)


# todo: 第四步：调用Agent
query = "2+1*6+100*20*1+5等于多少？"
result = agent.invoke(query)

"""
如何实现早停：

agent_executor = AgentExecutor.from_agent_and_tools(
    agent=agent,
    tools=tools,
    # 核心早停参数开始
    max_iterations=5,         # 最多循环思考/行动 5 次，防止无限循环[citation:2,4,6]
    max_execution_time=120,  # 最长运行 120 秒，防止单次任务卡死[citation:2,6]
    early_stopping_method="generate", # 达到上限时的兜底策略[citation:2,4,7]
    # 核心早停参数结束
    handle_parsing_errors=True # 建议开启，自动修正大模型输出格式错误导致的死循环[citation:1,5]
)

# 4. 运行 Agent
response = agent_executor.invoke({"input": "帮我调研一下最新的AI趋势，并总结成报告"})

"""

print(f'result: {result["output"]}')