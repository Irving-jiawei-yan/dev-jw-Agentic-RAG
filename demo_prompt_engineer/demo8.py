import json, os
from langchain_core.messages import messages_from_dict, message_to_dict
from langchain_core.chat_history import BaseChatMessageHistory, BaseMessage
from typing import Sequence, List
from langchain_openai import ChatOpenAI
from langchain_core.chat_history import InMemoryChatMessageHistory
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate,ChatPromptTemplate,MessagesPlaceholder

class FileChatMessageHistory(BaseChatMessageHistory):
    def __init__(self,session_id,storage_path):
        self.session_id = session_id
        self.storage_path = storage_path
        self.file_path = os.path.join(self.storage_path,self.session_id +'.json')
        os.makedirs(os.path.dirname(self.file_path),exist_ok=True)
        
    @property
    def messages(self) -> list[BaseMessage]:
        file_path = self.file_path
        try:
            with open(file_path,
                "r",
                encoding="utf-8",
                ) as f:
                messages_data = json.load(f)
                return messages_from_dict(messages_data)
        except FileNotFoundError:
            return []

    def add_messages(self, messages: Sequence[BaseMessage]) -> None:
        all_messages = list(self.messages)  # Existing messages
        all_messages.extend(messages)  # Add new messages

        serialized = [message_to_dict(message) for message in all_messages]
        file_path =self.file_path
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(serialized, f)

    def clear(self) -> None:
        file_path = self.file_path
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump([], f)




def print_prompt(full_prompt):
    print("="*20+'\n', full_prompt.to_string(), "="*20+'\n')
    return full_prompt

model = ChatOpenAI(model='qwen3.5-9b-gptq',
                    base_url = "http://host.docker.internal:8001/v1",
                    api_key='123',
                    extra_body={"chat_template_kwargs": {"enable_thinking": False} } # 禁用思考过程
                    )

# prompt = PromptTemplate.from_template(
#     "你需要根据对话历史回应用户问题。对话历史: {chat_history}。用户当前输入: {input}, 请给出回应"
# )
prompt = ChatPromptTemplate.from_messages([
    ("system", "你是一个助手，你需要根据对话历史回答用户问题,对话历史："),
    MessagesPlaceholder("chat_history"),
    ("human", "请回答以下问题：{input}"),
])
base_chain = prompt | print_prompt | model | StrOutputParser()

chat_history_store = {}  # 存放多个会话ID所对应的历史会话记录
def get_history(session_id):
    return FileChatMessageHistory(session_id,'./tmp/chat_history')

# 通过RunnableWithMessageHistory获取一个新的带有历史记录功能的chain
conversation_chain = RunnableWithMessageHistory(
    base_chain,        # 被附加历史消息的Runnable，通常是chain
    get_history,       # 获取历史会话的函数
    input_messages_key="input",      # 声明用户输入消息在模板中的占位符
    history_messages_key="chat_history"  # 声明历史消息在模板中的占位符
)

if __name__ == '__main__':
    # 如下固定格式，配置当前会话的ID
    session_config = {"configurable": {"session_id": "user_001"}}

    res = conversation_chain.invoke({"input": "小明有一只猫"}, session_config)
    print("第一次执行:",res)
    res = conversation_chain.invoke({"input": "小刚有两只狗"}, session_config)
    print("第二次执行:",res)
    # res = conversation_chain.invoke({"input": "共有几只宠物？"}, session_config)
    # print("第三次执行:",res)