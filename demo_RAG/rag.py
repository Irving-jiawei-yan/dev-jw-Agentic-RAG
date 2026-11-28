from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough, RunnableWithMessageHistory, RunnableLambda
from file_history_store import get_history
from vector_stores import VectorStoreService
import config_data as config
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

from langchain_openai import ChatOpenAI
from langchain_openai.embeddings import OpenAIEmbeddings
base_embedding = OpenAIEmbeddings(
    model="bge-m3",
    openai_api_base="http://host.docker.internal:8007/v1", # vllm服务地址
    openai_api_key="dummy-key", # vllm不需要真实key，随便填
)
chat_model = ChatOpenAI(model='qwen3.5-9b-gptq',
                    base_url = "http://host.docker.internal:8001/v1",
                    api_key='123',
                    extra_body={"chat_template_kwargs": {"enable_thinking": False} } # 禁用思考过程
                    )
def print_prompt(prompt):
    print("="*20)
    print(prompt.to_string())
    print("="*20)

    return prompt


class RagService(object):
    def __init__(self):

        self.vector_service = VectorStoreService(
            embedding=base_embedding
        )

        self.prompt_template = ChatPromptTemplate.from_messages(
            [
                ("system", "以我提供的已知参考资料为主，"
                 "简洁和专业的回答用户问题。参考资料:{context}。"
                 "并且我提供用户的对话历史记录，如下："),
                 MessagesPlaceholder("history"),
                ("user", "请回答用户提问：{input}")
            ]
        )

        self.chat_model = chat_model

        self.chain = self.__get_chain()

    def __get_chain(self):
        """获取最终的执行链"""
        retriever = self.vector_service.get_retriever()

        def format_document(docs: list[Document]):
            if not docs:
                return "无相关参考资料"

            formatted_str = ""
            for doc in docs:
                formatted_str += f"文档片段：{doc.page_content}\n文档元数据：{doc.metadata}\n\n"

            return formatted_str

        def format_for_retriever(value: dict) -> str:
            return value["input"]

        def format_for_prompt_template(value: dict) -> str:
            # {input, context, history}
            new_value = {}
            new_value["input"] = value["input"]["input"]
            new_value["context"] = value["context"]
            new_value["history"] = value["input"]["history"]
            return new_value

        # chain = (
        #     {
        #         "input": RunnablePassthrough(),
        #         "context": RunnableLambda(format_for_retriever) | retriever | format_document
        #     } | RunnableLambda(format_for_prompt_template) | self.prompt_template | print_prompt | self.chat_model | StrOutputParser()
        # )

        chain = (
            {
                "input": RunnablePassthrough(),
                "context": RunnableLambda(format_for_retriever) | retriever | format_document
            } | RunnableLambda(format_for_prompt_template) | self.prompt_template | self.chat_model | StrOutputParser()
        )

        conversation_chain = RunnableWithMessageHistory(
            chain,
            get_history,
            input_messages_key="input",
            history_messages_key="history",
        )

        return conversation_chain


if __name__ == '__main__':
    # session id 配置
    session_config = {
        "configurable": {
            "session_id": "user_001",
        }
    }
    # questions = [
    #     "春天穿什么衣服？",
    #     "针织毛衣如何保养？",
    #     "我身高165，尺码推荐",
    #     "黄皮适合什么颜色？"
    # ]
    # for question in questions:
    #     print(f"\n{'='*50}")
    #     print(f"问题: {question}")
    #     res = RagService().chain.invoke({"input": question}, session_config)
    #     print(f"回答: {res}")
    #     break
    # res = RagService().chain.invoke({"input": "针织毛衣如何保养？"}, session_config)
    # res = RagService().chain.invoke({"input": "我身高165，尺码推荐"}, session_config)
    # res = RagService().chain.invoke({"input": "我身高170，体重75kg，尺码推荐"}, session_config)
    res = RagService().chain.invoke({"input": "春天穿什么衣服？"}, session_config)
    print(res)

    # from langchain_openai.embeddings import OpenAIEmbeddings
    # base_embedding = OpenAIEmbeddings(
    #     model="bge-m3",
    #     openai_api_base="http://host.docker.internal:8007/v1",
    #     openai_api_key="dummy-key",
    # )
    
    # service = VectorStoreService(base_embedding)
    
    # # 检查向量库中有多少条数据
    # collection = service.vector_store._collection
    # print(f"向量库中的文档总数: {collection.count()}")
    
    # # 查看所有文档的元数据（看来源文件）
    # all_data = collection.get(include=['metadatas', 'documents'])
    # print("\n所有文档来源:")
    # for i, meta in enumerate(all_data['metadatas']):
    #     print(f"{i+1}. {meta.get('source', '未知')} - {all_data['documents'][i][:50]}...")
