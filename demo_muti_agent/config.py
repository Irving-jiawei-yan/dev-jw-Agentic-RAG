



class Config:
    def __init__(self):
        self.chatmodel_base_url = "https://api.baichuan-ai.com/v1/"
        self.embedding_base_url = "http://192.168.18.237:8007/v1"
        self.api_key = "sk-78bc60a41cba13048c59cc60034bb30b"
        self.chatmodel = "Baichuan4-Air"
        self.embedding = "bge-m3"
        self.extra_body={"chat_template_kwargs": {"enable_thinking": False} }