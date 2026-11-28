"""
1. 本节学习目标, 即: PyDantic 和 前两种方式的区别?
    C01: 手动Json方式:     手写完整的Json Schema, 最灵活但最啰嗦.
    C02: @tool装饰器方式:  一行@tool自动生成 Schema, 最简洁.
    C03: Pydantic方式:    用Pydantic模型定义参数, 自动校验 + 手动控制执行逻辑.

2. 大白话总结.
    C01是"手写配置", C02是自动生成, C03是"强类型校验.

3. Pydantic是什么?
    它是Python中最流行的数据验证库, 它通过类型注解来定义数据模型.
    作用1: 定义工具的参数结构, 例如: a: int, b: int
    作用2: 自动校验参数类型
    作用3: 提供清晰的代码结构, 参数定义和执行逻辑封装在1个类中.
    大白话解释:
        @tool     方式是'你只管写函数', 框架帮你搞定一下.
        Pydantic: 方式是'你自己定义数据模型, 自己写执行逻辑, 但验证由框架自动完成'

4. Pydantic方式的核心流程 -> 数据流推演
    用户输入:   "2 + 1等于多少?"
        ↓
        ↓  ♥️第1次调用 LLM♥️
    模型返回:  tool_calls = [{"id": "call_abc", "name":"add", "args":{"a":2, "b":1}}]
        ↓
        ↓  ♥️本地代码执行 -> 本地代码执行 Pydantic 特有的两阶段♥️
    阶段1: tool_instance = Add(**tool_call["args"])               # 实例化Add类, 自动校验 a=1, b=1是否合法.
    阶段2: tool_output = tool_instance.invoke(tool_call["arg"])   # 调用invode方法执行加法.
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
"""
Pydantic 是一个 Python 库，用于数据验证和序列化。
它通过使用 Python 类型注解（type hints）来定义数据模型，
并提供强大的数据验证功能。Pydantic 基于 Python 的 dataclasses 和 typing 模块，
允许开发者定义结构化的数据模型，并自动验证输入数据是否符合指定的类型和约束。
"""
from pydantic.v1 import BaseModel, Field

from agent_learn.config import Config

conf = Config()

# todo: 第一步：定义工具函数
class Add(BaseModel):
    """
    将两个数字相加
    """
    a: int = Field( ..., description="第一个数字")
    b: int = Field(..., description="第二个数字")

    def invoke(self, args):
        # 验证参数
        # self.__class__(a = 1 , b =2 )：调用构造方法
        tool_instance = self.__class__(**args)  # 自动验证 a 和 b
        # todo 如果有自定义逻辑，写在这里
        return tool_instance.a + tool_instance.b

class Multiply(BaseModel):
    """
    将两个数字相乘
    """
    a: int = Field(..., description="第一个数字")
    b: int = Field(..., description="第二个数字")

    def invoke(self, args):
        # 验证参数
        tool_instance = self.__class__(**args)  # 自动验证 a 和 b
        return tool_instance.a * tool_instance.b

# 定义 JSON 格式的工具 schema
tools = [Add, Multiply]


# todo: 第二步：初始化模型
llm = ChatOpenAI(base_url=conf.base_url,
                 api_key=conf.api_key,
                 model=conf.model_name,
                 temperature=0.1)
# 绑定工具，允许模型自动选择工具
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
            selected_tool = {"add": Add, "multiply": Multiply}[tool_call["name"].lower()]
            # 实例化工具类并调用 invoke
            tool_instance = selected_tool(**tool_call["args"])
            tool_output = tool_instance.invoke(tool_call["args"])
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