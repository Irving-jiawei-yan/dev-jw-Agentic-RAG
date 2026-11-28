"""
=======================================================================================
                        Agent 反思模式 -> Reflection Pattern
=======================================================================================
1. 该脚本做什么?
    演示Agent的反思模式 -> Agent根据外部反馈, 对自己的输出进行反思和优化.
    这是五种Agentic模式中的"质量保证"环节, 让Agent具备自我迭代的能力.

2. 思路步骤
    1. 创建大语言模型实例, 配置API参数
    2. 构建初始响应链, 用于生成初次回答
    3. 构建反思链, 用于根据用户反馈优化回答
    4. 实现完整的反思流程 -> 包括初答, 反馈接收和优化
    5. 测试反思模式对回答质量的提升效果.

3. 核心要点
    1. 反思模式让Agent能够基于反馈改进自己的回答
    2. 流程: 初始回答 -> 接收反馈 -> 反思优化 -> 输出改进后的回答
    3. 适用于 需要高质量输出的场景 -> 内容生成, 代码审查, 报告撰写等.
    4. 可以多次迭代, 逐步逼近最优答案.

4.数据流推演
    用户查询: "请用一句话介绍一下 LangChain。"
        ↓
    LLM生成初始回答: "LangChain 是一个开源的 LLM 应用开发框架，"
        ↓
    用户反馈: "你的回答太简单了，请更详细的解释一下..."
        ↓
    LLM反思和优化:
        "反思: 之前的回答确实太简略了..."
        ....
        ↓
    输出优化后的回答 -> 更详细, 更准确
        ↓
    用户看到改进后的高质量回答.


5. 与ReAct模式的区别
    <<对比维度>>            <<ReAct模式>>                 <<反思模式>>
    反馈来源                工具执行结果(Observation)      用户或外部系统的评价
    优化对象                下一步行动                     已经生成的输出内容
    迭代方式                多轮推理 + 行动循环             多轮生成 + 优化循环
    适用场景                需要多步推理的任务               需要高质量输出的任务

6. 关键设计
    1. 使用两个独立的Chain: 1个负责生成初始回答, 1个负责反思优化.
    2. 反思 Prompt包括: 上一轮的回答 + 用户反馈 + 生成改进版本
    3. 可扩展为 多轮迭代 -> 本案例是 单次反思,  生产环境按需循环多次即可.

7. 扩展思考
    Q: 如果没有用户反馈, Agent能否自动反思?
    A: 可以! 使用"自我一致性" 或 "自我批评"Prompt, 让Agentic自己检查自己的输出.

    Q: 反思模式 和 ReAct模式如何结合?
    A: 在ReAct循环的每个"观察"步骤后, 插入反思环节, 检查工具执行结果是否合理.
"""


# todo 1：导入依赖
# 说明：引入 LLM、提示模板和输出解析器

from langchain_openai import ChatOpenAI              # 1. LLM 模型
from langchain_core.prompts import ChatPromptTemplate # 2. 提示模板
from langchain_core.output_parsers import StrOutputParser  # 3. 字符串输出解析器
from agent_learn.config import Config                # 4. 项目配置


# todo 2：初始化配置和模型
# 说明：从 config.py 读取 API 配置，创建 LLM 实例

conf = Config()

llm = ChatOpenAI(
    base_url=conf.base_url,       # 1. API 地址
    api_key=conf.api_key,         # 2. API 密钥
    model=conf.model_name,        # 3. 模型名称
    temperature=0.1               # 4. 低温度保证回答确定性
)


# todo 3：初始响应 Chain
# 说明：用于生成第一次的回答，基于用户问题

# 1. 创建初始响应提示模板
initial_response_prompt = ChatPromptTemplate.from_template(
    "请根据以下问题给出你的初步回答: {question}"
)

# 2. 构建 Chain：提示 → LLM → 输出解析器
initial_response_chain = initial_response_prompt | llm | StrOutputParser()


# todo 4：反思 Chain
# 说明：用于接收用户反馈并优化回答，核心是"反思"能力

# 1. 创建反思提示模板
#    包含：上一轮的回答 + 用户反馈 → 生成改进版本
reflection_prompt = ChatPromptTemplate.from_template(
    """你是一个专业的、善于反思的AI助手。你之前给出了以下回答：
---
{previous_response}
---
现在，你收到了用户对你的回答给出的反馈：
---
{user_feedback}
---
请根据用户的反馈，认真反思你之前的回答，并生成一个更准确、更完善的新回答。
新回答:"""
)

# 2. 构建 Chain：提示 → LLM → 输出解析器
reflection_chain = reflection_prompt | llm | StrOutputParser()


# todo 5：模拟反思过程
# 说明：模拟一个完整的反思流程，从初始响应到优化后的响应

def reflect_and_refine(query: str, feedback: str):
    """
    模拟一个完整的反思过程，从初始响应到优化后的响应。

    参数：
        query: 用户查询
        feedback: 用户反馈（指出初始回答的不足）

    返回：
        优化后的回答
    """
    print("--- 启动反思模式 ---")
    print(f"用户查询: {query}")

    # 1. 生成初始响应
    print("\n生成初步响应...")
    initial_response = initial_response_chain.invoke({"question": query})
    print(f"LLM 初步响应:\n{initial_response}")

    # 2. 模拟用户反馈（实际场景可来自用户输入或自动化评估）
    print(f"\n用户反馈:\n{feedback}")

    # 3. 基于反馈进行反思并生成新回答
    print("\nLLM 正在反思并生成新响应...")
    refined_response = reflection_chain.invoke({
        "previous_response": initial_response,
        "user_feedback": feedback
    })

    # 4. 输出优化后的回答
    print("\n--- LLM 经过反思后的新响应 ---")
    print(refined_response)

    return refined_response


# todo 6：程序入口
# 说明：运行一个示例，展示反思模式的完整流程
if __name__ == "__main__":
    # 1. 模拟用户查询
    initial_question = "请用一句话介绍一下 LangChain。"

    # 2. 模拟用户反馈（指出初步回答的不足）
    user_feedback_text = "你的回答太简单了，请更详细地解释一下 LangChain 的核心概念，比如 Agent 和 Chain 的区别。"

    # 3. 运行反思过程
    reflect_and_refine(initial_question, user_feedback_text)

