from dotenv import load_dotenv
import os
load_dotenv()

# 百川模型
base_url = os.getenv("BAICHUAN_BASE_URL","https://api.baichuan-ai.com/v1/")
api_key = os.getenv("BAICHUAN_API_KEY","")
chat_model = os.getenv("BAICHUAN_CHAT_MODEL","Baichuan4-Air")



class Config:
    def __init__(self):
        self.chatmodel_base_url = base_url
        self.embedding_base_url = "http://192.168.18.237:8007/v1"
        self.api_key = api_key
        self.chatmodel = chat_model
        self.embedding = "bge-m3"
        self.extra_body={"chat_template_kwargs": {"enable_thinking": False} }


if __name__ == "__main__":
    config = Config()
    print(config.chatmodel)