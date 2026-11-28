"""
需求：实现多智能体协作模式，不同专业Agent协同完成复杂任务
思路步骤：
    1. 创建大语言模型实例，配置API参数
    2. 定义不同功能的工具函数（计算类、信息查询类等）
    3. 创建专业Agent（如计算专家、信息专家），各自拥有特定工具集
    4. 构建多Agent协作工作流，分配任务给对应专业Agent
    5. 整合各Agent结果，生成最终统一回答
    6. 测试多Agent协作对复杂任务的处理能力

调用流程示意图:
┌─────────────────────────────────────────────────────────┐
│  用户输入 → multi_agent_workflow(query)                   │
└──────────────────────┬──────────────────────────────────┘
                       ▼
          ┌────────────────────────────┐
          │ coordinator_chain (LLM)    │  意图识别
          │ 分析用户请求，输出JSON        │  返回任务分配
          └────────────┬───────────────┘
                       ▼
              {"tasks": [
                {"agent": "math_executor", "input": "..."},
                {"agent": "info_executor", "input": "..."}
              ]}
                       │
          ┌────────────┴───────────────┐
          │ 代码解析JSON，遍历tasks       │  直接调用对应Agent
          │ for task in tasks:         │
          │   agent_map[task].invoke() │
          └──────┬─────────────┬───────┘
                 ▼             ▼
        ┌──────────────┐ ┌──────────────┐
        │math_executor │ │info_executor │
        │(计算专家)     │ │(信息专家)     1 │
        └──────┬───────┘ └──────┬───────┘
               │                │
          tools:[multiply,  tools:[search_weather,
            add]               get_current_date]
               │                │
               ▼                ▼
         返回计算结果       返回查询结果
               │                │
               └───────┬────────┘
                       ▼
              汇总所有结果 → final_answer

=======================================================================================
                        Agent 规划模式 -> Planning Pattern
=======================================================================================
1. 该脚本做什么?
    演示多智能体协作 -> 多个专业Agent分工合作, 共同完整复杂任务.
    这是五种Agentic模式中 最高级的一种, 通过"团队协作"实现 1 + 1 > 2 的效果.

2. 核心要点
    1. 每个Agentic专注特定领域(计算专家, 信息专家...), 各司其职
    2. 主程序负责任务分配 和 结果汇总
    3. 多个Agent并行 或者 串行执行, 最后由 协调者 整合输出.
    4. 适合需要多领域知识的复杂任务.

3. 数据流推演
    用户请求: "请先计算25 乘以 4, 然后告诉我北京今天的天气 和 当前日期"
        ↓
    主程序分配任务:
      - 计算专家: 计算 25 乘以 4
      - 信息专家: 查询北京今天天气 和 当前日期
        ↓
    [计算专家] 执行乘法 -> 返回 100
        ↓
    [信息专家] 查询天气 -> "北京晴天, 25°C"
    [信息专家] 查询日期 -> "2026年07月28日"
        ↓
    主程序汇总结果 -> LLM 生成综合回答.
      "25 乘以4等于100, 北京今天天是晴天, 气温为25度, 当前日期是2026年07月28日。"
        ↓
    用户看到最终回答

4. 与 规划模式的区别.
    <<对比维度>>        <<规划模式>>            <<多智能体模式>>
    任务分解方式          Planner自动分解         主程序手动分配
    执行者数量           单个Agent(ReAct)       多个专业 Agent
    专业化程度           通用Agent              各Agent专注特定领域
    协作方式            串行执行任务             各Agentic独立执行, 最后汇总
    扩展性              低(仅单Agent)           高(可随时增加新Agent)


5. 关键设计
    1. 每个Agent拥有独立的工具集, 例如: 数学专家 math_tools, 信息专家: info_tools
    2. 每个Agent有独立的 Prompt(系统角色不同)
    3. 主程序负责任务分类 + 结果汇总 -> 使用 LLM生成最终回答.
    4. 各个Agent之间独立执行, 互不干扰.

6. 扩展思考
    Q: 多智能体 vs 单Agentic规划模式
    A:
        - 单Agent规划: 一个通用Agent处理所有任务(但容易混淆不同领域的工具)
        - 多智能体: 多个专业Agentic各司其职(分工明确, 互不干扰)

    Q: 如何实现 Agent之间的动态任务分配?
    A: 可以增加1个"调度器"Agent, 根据任务类型自动路由给对应的专家Agent.

    Q: 如何让 Agent之间相互协作?
    A: 可以引入 Agent-to-Agent(A2A)协议, 让一个Agent主动向另1个Agent请求帮助.

    Q: 如果新增1个"推荐专家"Agent, 需要修改哪些代码?
    A: 只需定义新Agent和工具, 然后在主程序中(调度器)新增1个分配步骤即可, 现有代码无需改动.



"""


# todo 1：导入依赖
# 说明：引入 Prompt 模板、LLM、工具、Agent 组件和配置
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder, SystemMessagePromptTemplate, \
    HumanMessagePromptTemplate  # 1. Prompt 相关组件
from langchain_openai import ChatOpenAI              # 2. LLM 模型
from langchain_core.tools import tool                # 3. 工具装饰器
from langchain.agents import AgentExecutor, create_tool_calling_agent  # 4. Agent 组件
from langchain_core.output_parsers import StrOutputParser  # 5. 输出解析器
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
# 说明：为不同领域的专家 Agent 定义专属工具

# 3.1 计算工具（计算专家专用）
@tool
def multiply(a: int, b: int) -> int:
    """用于计算两个整数的乘积。"""
    print(f"\n[计算专家] -> 正在执行乘法: {a} * {b}")
    return a * b


@tool
def add(a: int, b: int) -> int:
    """用于计算两个整数的和。"""
    print(f"\n[计算专家] -> 正在执行加法: {a} + {b}")
    return a + b


# 3.2 信息查询工具（信息专家专用）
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


@tool
def get_current_date() -> str:
    """用于获取当前日期。"""
    print("\n[信息专家] -> 正在获取当前日期...")
    import datetime
    return datetime.date.today().strftime("%Y年%m月%d日")


# todo 4：创建 Agent 1——计算专家
# 说明：计算专家 Agent 拥有数学计算工具（multiply, add）

# 4.1 定义计算专家的工具列表
math_tools = [multiply, add]

# 4.2 定义计算专家的 Prompt
math_prompt = ChatPromptTemplate.from_messages([
    SystemMessagePromptTemplate.from_template("你是一个强大的数学计算专家，可以访问和使用各种数学工具。"),
    HumanMessagePromptTemplate.from_template("{input}"),
    MessagesPlaceholder(variable_name="agent_scratchpad")
])

# 4.3 创建计算专家 Agent
math_agent = create_tool_calling_agent(llm, math_tools, math_prompt)

# 4.4 创建计算专家执行器
math_executor = AgentExecutor(
    agent=math_agent,
    tools=math_tools,
    verbose=True          # 打印详细执行日志
)


# todo 5：创建 Agent 2——信息专家
# 说明：信息专家 Agent 拥有信息查询工具（search_weather, get_current_date）

# 5.1 定义信息专家的工具列表
info_tools = [search_weather, get_current_date]

# 5.2 定义信息专家的 Prompt
info_prompt = ChatPromptTemplate.from_messages([
    SystemMessagePromptTemplate.from_template("你是一个强大的信息查询专家，可以访问和使用各种查询工具。"),
    HumanMessagePromptTemplate.from_template("{input}"),
    MessagesPlaceholder(variable_name="agent_scratchpad")
])

# 5.3 创建信息专家 Agent
info_agent = create_tool_calling_agent(llm, info_tools, info_prompt)

# 5.4 创建信息专家执行器
info_executor = AgentExecutor(
    agent=info_agent,
    tools=info_tools,
    verbose=True          # 打印详细执行日志
)


# todo 6：多智能体协作工作流
# 说明：主程序负责任务分配、各Agent执行、结果汇总

def multi_agent_workflow(query: str, math_task: str, info_task: str):
    """
    多智能体协作工作流

    参数：
        query: 用户原始请求
        math_task: 分配给计算专家的任务
        info_task: 分配给信息专家的任务
    """
    print("--- 启动多智能体协作流程 ---")
    print(f"\n用户原始请求: {query}")

    # 6.1 分配任务给计算专家
    print("\n[主程序] -> 将任务分配给计算专家...")
    math_result = math_executor.invoke({"input": math_task}).get("output")
    print(f"\n[主程序] -> 计算专家返回结果: {math_result}")

    # 6.2 分配任务给信息专家
    print("\n[主程序] -> 将任务分配给信息专家...")
    info_result = info_executor.invoke({"input": info_task}).get("output")
    print(f"\n[主程序] -> 信息专家返回结果: {info_result}")

    # 6.3 汇总结果（使用 LLM 生成综合回答）
    print("\n[主程序] -> 使用大模型进行最终总结...")

    # 创建总结 Prompt
    summarize_prompt = ChatPromptTemplate.from_messages([
        ("system", "你是一个善于总结和整合信息的助手。请根据以下信息，为用户原始请求生成一个完整的回答。"),
        ("human",
         f"用户请求: {query}\n\n计算结果: {math_result}\n\n信息查询结果: {info_result}\n\n请整合以上信息，生成一个连贯的最终回答。")
    ])

    # 创建总结链
    summarize_chain = summarize_prompt | llm | StrOutputParser()
    final_answer = summarize_chain.invoke({"query": query})

    # 6.4 输出最终结果
    print("\n--- 协作流程已完成！---")
    print(f"最终综合回答:\n{final_answer}")
    return final_answer


# todo 7：程序入口
if __name__ == "__main__":
    # 1. 定义用户请求和子任务
    original_query = "请先计算 25 乘以 4，然后告诉我北京今天的天气和当前日期。"
    math_task = "计算 25 乘以 4"
    info_task = "查询北京今天的天气和当前日期"

    # 2. 启动多智能体工作流
    multi_agent_workflow(original_query, math_task, info_task)

