from abc import ABC, abstractmethod
from typing import Optional
from langchain_core.embeddings import Embeddings
# from langchain_community.chat_models.tongyi import BaseChatModel
from langchain_core.language_models.chat_models import BaseChatModel
from utils.config_handler import rag_conf

from langchain_openai import ChatOpenAI
from langchain_openai.embeddings import OpenAIEmbeddings
base_embedding = OpenAIEmbeddings(
    model=rag_conf["chat_model_name"],
    openai_api_base=rag_conf["embedding_api_base"], # vllm服务地址
    openai_api_key=rag_conf["embedding_api_key"], # vllm不需要真实key，随便填
)
chat_model = ChatOpenAI(model=rag_conf["chat_model_name"],
                    base_url = rag_conf["chat_api_base"],
                    api_key=rag_conf["chat_api_key"],
                    extra_body={"chat_template_kwargs": {"enable_thinking": False} } # 禁用思考过程
                    )



class BaseModelFactory(ABC):
    @abstractmethod
    def generator(self) -> Optional[Embeddings | BaseChatModel]:
        pass


class ChatModelFactory(BaseModelFactory):
    def generator(self) -> Optional[Embeddings | BaseChatModel]:
        return ChatTongyi(model=rag_conf["chat_model_name"])


class EmbeddingsFactory(BaseModelFactory):
    def generator(self) -> Optional[Embeddings | BaseChatModel]:
        return DashScopeEmbeddings(model=rag_conf["embedding_model_name"])


chat_model = ChatModelFactory().generator()
embed_model = EmbeddingsFactory().generator()
