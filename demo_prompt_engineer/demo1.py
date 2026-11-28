from openai import OpenAI
import json
import os

key = os.getenv("OPENAI_API_KEY")
api_key =  key if key else '123'
print(api_key)
# client  = OpenAI(base_url="http://localhost:11434/v1",
# client  = OpenAI(base_url="http://host.docker.internal:11434/v1",
client  = OpenAI(base_url="http://host.docker.internal:8001/v1",
                 api_key=api_key)

schema = {'金融': ['日期', '股票名称', '开盘价', '收盘价', '成交量']}

examples = {
'金融': [{
'content': '2023-01-10，股市震荡。股票古哥-D[EOOE]美股今日开盘价100美元，一度飙升至105美元，随后回落至98美元，最终以102美元收盘，成交量达到520000。',
'answers': {
    '日期': ['2023-01-10'],
    '股票名称': ['古哥-D[EOOE]美股'],
    '开盘价': ['100美元'],
    '收盘价': ['102美元'],
    '成交量': ['520000'],
            }
        }]
            }


messages = [
{'role': 'system', 'content': f"现在你需要帮助我完成信息抽取任务，当我给你一个句子时，你需要帮我抽取出句子中{schema}实体信息，并按照JSON的格式输出，上述句子中没有的信息用['原文中未提及']来表示，多个值之间用','分隔。"}]

for key,value in examples.items():
    if key == "金融":
        for example in value:
            messages.append({'role':'user','content':example['content']})
            messages.append({'role':'assistant','content':json.dumps(example['answers'],ensure_ascii=False)})

ques = ['2023-02-15，寓意吉祥的节日，股票佰笃[BD]美股开盘价10美元，虽然经历了波动，但最终以13美元收盘，成交量微幅增加至460,000，投资者情绪较为平稳。',
'2023-04-05，市场迎来轻松氛围，股票盘古(0021)开盘价23元，尽管经历了波动，但最终以26美元收盘，成交量缩小至310,000，投资者保持观望态度。'
]
for q in ques:
    response = client.chat.completions.create(
        # model='llama3',
        model='qwen3.5-9b-gptq',
        # stream=True,
        messages=messages + [{'role':'user','content':f"按照上述的示例，抽取这个句子的信息：{q}"}]
    )
    # print(messages + [{'role':'user','content':f"按照上述的示例，抽取这个句子的信息：{q}"}])
    print(response.choices[0].message.content)

    # raw = response.choices[0].model_dump()
    raw = response.choices[0]
    print(raw)
    break

    # print("=== 推理结果 ===")
    # print("finish_reason:", raw["finish_reason"])
    # print("content:", raw["message"]["content"])
    # print("reasoning:", raw["message"]["reasoning"])