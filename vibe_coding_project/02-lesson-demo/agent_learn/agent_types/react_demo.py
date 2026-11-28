import json

import dashscope
import re


# 调用Qwen模型
def call_qwen(prompt):
    response = dashscope.Generation.call(
        model='qwen-max',
        messages=[{'role': 'user', 'content': prompt}],
        temperature=0.5
    )
    if response.status_code == 200:
        return response.output['text']
    else:
        return f"Error: {response.message}"


# 1. 准备工具
def add(a, b):
    return a + b


def multiply(a, b):
    return a * b


tools = [
    {
        "name": "add",
        "description": "加法，实现两个整数相加",
        "properties": {
            "a": {
                "type": "int",
                "description": "第一个数字"
            },
            "b": {
                "type": "int",
                "description": "第二个数字"
            },
        }
    },
    {
        "name": "multiply",
        "description": "乘法，实现两个整数相乘",
        "properties": {
            "a": {
                "type": "int",
                "description": "第一个数字"
            },
            "b": {
                "type": "int",
                "description": "第二个数字"
            },
        }
    }
]

tool_dict = {
    "add": add,
    "multiply": multiply
}

# 2. 准备提示词和模型
history = []
query = "1+2*3等于多少"

for i in range(5):
    # 提示词需要包含的变量：可用工具、短期记忆(上几步怎么的思考的，执行了什么工具，得到了什么结果)、用户原始的问题
    # 需要注意的点： 提示词的输出，必须是 Thought、Action、Action Input 输出
    prompt = f"""
    你是一个react范式的agent机器人，能够执行：思考 -> 行动 -> 观察的过程, 必须按照以下格式进行输出：
    
    Thought: <你的思考>
    Action: <要执行的动作，从 [{', '.join(tool_dict.keys())}] 中选择，或 Final Answer>
    Action Input: <动作输入，以变量名:变量值的形式输出, json格式>
    
    可用工具:{tools}
    
    历史执行结果:{history}
    
    问题：{query}
    """

    result = call_qwen(prompt)

    # 解析输出
    thought_match = re.search(r"Thought:\s*(.*)", result)
    action_match = re.search(r"Action:\s*(.*)", result)
    input_match = re.search(r"Action Input:\s*(.*)", result)

    thought = thought_match.group(1).strip()
    action = action_match.group(1).strip()
    action_input = input_match.group(1).strip() if input_match else ""

    history.append(f"Thought:{thought}")
    history.append(f"Action:{action}")

    # 3. 对模型的输出Action进行判断：如果最终答案，结束循环；如果是工具调用，执行对应的工具
    # 如果是最终答案
    if action == "Final Answer":
        print("✅ 任务完成！最终答案：")
        print(f"   {action_input}\n")
        break

    if action in tool_dict:
        tool = tool_dict[action]
        args = json.loads(action_input)
        # TODO 执行工具
        tool_call_result = tool(**args)
        history.append(f"Action Input: {action_input}")
        history.append(f"Observation: {tool_call_result}")
    else:
        history.append(f"Action Input: {action_input}")
        history.append(f"Observation: 没有对应的工具，执行失败")
        break
print("\n".join(history))