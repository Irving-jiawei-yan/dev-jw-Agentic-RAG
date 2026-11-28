"""
1. C02_annotation.py 较之于 C01_define_too.py 的区别?
    C01版本: 我们手动编写了庞大的Json Schema(工具说明书), 代码冗长且容易出错.
    C02版本: 使用LangChain的 @tool装饰器, 让框架自动帮我们生成工具说明书.
    大白话解释:
        C01: 手动模式, 我们需要写 {"type": "function“， ”function“： {。。。。}} 一大坨。
        C02： 装饰器方式， 只需要写 @tool一行， 框架帮你生动生成那一大坨。

2. 关键差异
    1. 被 @tool装饰后， add不再是普通函数， 而是工具对象。
    2. tools列表中放的是 工具对象， 不是函数名。
    3. 函数的文档字符串（doc string）必须写清楚.
    4. 数据流推演.
        用户输入:   "2 + 1等于多少?"
            ↓
            ↓  ♥️第1次调用 LLM♥️
        模型返回:  tool_calls = [{"id": "call_abc", "name":"add", "args":{"a":2, "b":1}}]
            ↓
            ↓  ♥️本地代码执行♥️
        代码逻辑: 从字典 {"add": add函数, "multiply": multiply函数, ...} 取出 add
        函数调用: add(**{"a":2, "b":1}) -> 得到结果: 3
            ↓
            ↓  ♥️组装消息♥️
        对话历史追加:  ToolMessage(content=3, tool_call_id="call_abc")
            ↓
            ↓  ♥️第2次调用 LLM♥️
        模型输出: "2+1等于3"      (自然语言回复)
"""
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, ToolMessage
from langchain_core.tools import tool

from agent_learn.config import Config

conf = Config()


# todo 1: ：定义工具函数 = 工具的具体实现逻辑 + 工具的描述
# 1.1 实现工具的逻辑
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


# 定义 JSON 格式的工具 schema
# 1.2 描述工具
tools = [
    add, multiply
]


# todo 2: 初始化模型
llm = ChatOpenAI(base_url=conf.base_url,
                 api_key=conf.api_key,
                 model=conf.model_name,
                 temperature=0.1)

# 绑定工具，允许模型自动选择工具
# 绑定工具: 把可用的工具列表随同query一起发送给大模型
llm_with_tools = llm.bind_tools(tools, tool_choice="auto")

# todo: 第三步：调用回复
query = "2+1等于多少？"
messages = [HumanMessage(query)]

try:
    # todo: 第一次调用
    ai_msg = llm_with_tools.invoke(messages)
    messages.append(ai_msg)
    print(f"\n第一轮调用后结果：\n{messages}")

    # 处理工具调用
    # 判断消息中是否有tool_calls，以判断工具是否被调用
    if hasattr(ai_msg, 'tool_calls') and ai_msg.tool_calls:
        for tool_call in ai_msg.tool_calls:
            # todo: 处理工具调用
            selected_tool = {"add": add, "multiply": multiply}[tool_call["name"].lower()]
            # TODO 需要注意，函数已经被@tool修饰过了，从这里取出来的selected_tool已经不在是函数地址，而是一个工具对象
            tool_output = selected_tool.invoke(tool_call["args"])
            messages.append(ToolMessage(content=tool_output, tool_call_id=tool_call["id"]))
        print(f"\n第二轮  message中增加tool_output 之后：\n{messages}")

        # todo: 第二次调用，将工具结果传回模型以生成最终回答
        final_response = llm_with_tools.invoke(messages)
        print(f"\n最终模型响应：\n{final_response.content}")
    else:
        print("模型未生成工具调用，直接返回文本:")
        print(ai_msg.content)
except Exception as e:
    print(f"模型调用失败: {str(e)}")
