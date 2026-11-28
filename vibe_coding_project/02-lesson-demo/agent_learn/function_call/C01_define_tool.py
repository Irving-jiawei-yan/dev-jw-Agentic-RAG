"""
1. 业务场景 -> 自定义Tool方式, 演示 FunctionCall的使用.
    用户问: "2 + 1 等于多少? "
    大模型(LLM)本身是个"文科生", 背过乘法口诀, 但让它做精确算术它容易"翻车"(产生幻觉)
    我们需要让模型学会"动手" -> 调用外部的计算器工具(即: Python函数)来算.

2. 数据流推演 -> 代码执行全流程视图.
    用户输入:   "2 + 1等于多少?"
        ↓
        ↓  ♥️第1次调用 LLM♥️
    模型返回:  tool_calls = [{"id": "call_abc", "name":"add", "args":{"a":2, "b":1}}]
        ↓
        ↓  ♥️本地代码执行♥️
    代码逻辑: 从字典 {"add": add函数, "multiply": multiply函数, ...} 取出 add
    函数调3用: add(**{"a":2, "b":1}) -> 得到结果: 3
        ↓
        ↓  ♥️组装消息♥️
    对话历史追加:  ToolMessage(content=3, tool_call_id="call_abc")
        ↓
        ↓  ♥️第2次调用 LLM♥️
    模型输出: "2+1等于3"      (自然语言回复)

3. 注意事项 -> 新手最容易踩的坑
    1. 模型不干活.
        LLM只返回Json格式的调用指令, 绝不真正执行函数, 执行权在我们代码手里.
    2. 描述定生死.
        tools里的description必须写清楚, 写模糊了模型就会选错工具.
    3. 必须二次调用.
        拿到执行结果后, 一定要再调一次LLM, 否则用户看到的是 Json乱码.
"""

# ChatOpenAI: 无论用DeepSeek还是Qwen, 只要接口兼容OpenAI, 就用它.
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, ToolMessage
from agent_learn.config import Config

# 创建配置对象 -> 从config.py文件中读取: BaseURL, ApiKey, 模型名等信息...
conf = Config()

# todo 1: 定义工具函数 = 工具的具体实现逻辑 + 工具的描述
# 这是本地真实的业务逻辑代码 -> 也是真正干活的函数.
# 1.1 实现工具的逻辑
def add(a: int, b: int) -> int:         # 工具函数: 加法运算
    """
    将数字a与数字b相加
    Args:
        a: 第一个数字
        b: 第二个数字
    """
    return a + b

def multiply(a: int, b: int) -> int:    # 工具函数: 减法运算
    """
    将数字a与数字b相乘
    Args:
        a: 第一个数字
        b: 第二个数字
    """
    return a * b



# 定义 JSON 格式的工具 schema
# 1.2 描述工具 -> 就是给模型看的说明书.
tools = [
    {  # 第1个工具函数的 JSON 格式描述(说明书), 固定格式.
        "type": "function",     # 表示: 这是一个如工具函数
        "function": {
            "name": "add",      # 函数标识符 -> 模型返回时, 会引用这个名字.
            "description": "将数字a与数字b相加",    # 核心: 模型是根据这句话判断是否调用这个工具函数的.
            "parameters": {     # 执行这个工具函数时, 需要的参数
                "type": "object",
                "properties": {
                    "a": {
                        "type": "integer",
                        "description": "第一个数字"
                    },
                    "b": {
                        "type": "integer",
                        "description": "第二个数字"
                    }
                },
                "required": ["a", "b"]      # 必填参数, 缺一不可.
            }
        }
    },


    {   # 第2个工具函数的 JSON 描述(说明书)
        "type": "function",
        "function": {
            "name": "multiply",
            "description": "将数字a与数字b相乘",
            "parameters": {
                "type": "object",
                "properties": {
                    "a": {
                        "type": "integer",
                        "description": "第一个数字"
                    },
                    "b": {
                        "type": "integer",
                        "description": "第二个数字"
                    }
                },
                "required": ["a", "b"]
            }
        }
    }
]



# todo 2: 初始化模型
llm = ChatOpenAI(base_url=conf.base_url,
                 api_key=conf.api_key,
                 model=conf.model_name,
                 temperature=0.1)   # 模型温度,越接近0, 模型决策越确定, 不随机发散.

# 绑定工具，允许模型自动选择工具
# 绑定工具: 把可用的工具列表随同query一起发送给大模型
llm_with_tools = llm.bind_tools(tools, tool_choice="auto")


# todo 3: 调用回复 -> 核心业务逻辑: 两轮调用 + 异常处理.
query = "2+1等于多少？"
messages = [HumanMessage(query)]

try:
    # todo 4: LLM 第一次调用
    ai_msg = llm_with_tools.invoke(messages)
    messages.append(ai_msg)
    print(f"\n第一轮调用后结果：\n{messages}")

    # 处理工具调用
    # 判断消息中是否有tool_calls，以判断工具是否被调用
    if hasattr(ai_msg, 'tool_calls') and ai_msg.tool_calls:
        for tool_call in ai_msg.tool_calls:
            # todo: 处理工具调用
            selected_tool = {"add": add, "multiply": multiply}[tool_call["name"].lower()]
            tool_output = selected_tool(**tool_call["args"])
            messages.append(ToolMessage(content=tool_output, tool_call_id=tool_call["id"]))
        print(f"\n第二轮  message中增加tool_output 之后：\n{messages}")

        # todo 5: LLM 第二次调用，将工具结果传回模型以生成最终回答
        final_response = llm_with_tools.invoke(messages)
        print(f"\n最终模型响应：\n{final_response.content}")
    else:
        print("模型未生成工具调用，直接返回文本:")
        print(ai_msg.content)
except Exception as e:
    print(f"模型调用失败: {str(e)}")


