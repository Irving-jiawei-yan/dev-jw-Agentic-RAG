# from langchain.llms.base import LLM
# from langchain.llms.utils import enforce_stop_tokens
# langchain == 1.2.12
# langchain-core == 1.2.19
from langchain_core.language_models.llms import LLM
from pydantic import PrivateAttr
from transformers import AutoTokenizer, AutoModel
from typing import List, Optional, Any

def enforce_stop_tokens(text: str, stop: list) -> str:
    if not stop:
        return text
    for s in stop:
        if s in text:
            text = text[: text.index(s)]
    return text.strip()
# 自定义GLM类
class ChatGLM2(LLM):
    max_token: int = 4096
    temperature: float = 0.8
    top_p: float = 0.9
    # tokenizer: object = None
    # model: object = None
    tokenizer: Optional[Any] = None
    model: Optional[Any] = None
    _history: List = PrivateAttr(default_factory=list)

    def __init__(self, **kwargs):
        # 传递参数给父类初始化
        super().__init__(**kwargs)

    @property
    def _llm_type(self) -> str:
        return "custom_chatglm2"

    # 定义load_model的方法
    def load_model(self, model_path=None):
        # 加载分词器
        self.tokenizer = AutoTokenizer.from_pretrained(model_path, trust_remote_code=True)
        # 加载模型
        self.model = AutoModel.from_pretrained(model_path, trust_remote_code=True).float()


    # 定义_call方法：进行模型的推理
    def _call(self,prompt: str, stop: Optional[List[str]] = None) -> str:
        response, _ = self.model.chat(self.tokenizer,
                                        prompt,
                                        history=self._history,
                                        temperature=self.temperature,
                                        top_p=self.top_p)

        if stop is not None:
            response = enforce_stop_tokens(response, stop)

        self.history = self._history + [[None, response]]
        return response

if __name__ == '__main__':
    llm = ChatGLM2()
    llm.load_model(model_path=r'/opt/yjw/model/chatglm2-6b-int4')
    print(f'llm--->{llm}')
    print(llm.invoke("我买的商品ABC123456来自于哪个仓库，从哪出发的，预计什么到达"))


