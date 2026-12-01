from dotenv import load_dotenv
import os
load_dotenv()

# 大模型：
# 百川模型
base_url = os.getenv("BAICHUAN_BASE_URL","https://api.baichuan-ai.com/v1/")
api_key = os.getenv("BAICHUAN_API_KEY","")
chat_model = os.getenv("BAICHUAN_CHAT_MODEL","Baichuan4-Air")

# 千问模型




# 数据库：
# mysql
mysql_url = os.getenv("MYSQL8_BASE_URL","")
mysql_user = os.getenv("MYSQL_USER","")
mysql_password = os.getenv("MYSQL_ROOT_PASSWORD","")
mysql_database =  os.getenv("MYSQL_DATABASE","")
# es
es_url = os.getenv("ES_BASE_URL","")

# milvus
milvus_url = os.getenv("MILVUS_BASE_URL","")
minio_address = os.getenv("MINIO_ADDRESS","")
minio_access_key = os.getenv("MINIO_ACCESS_KEY_ID","")
minio_access_secert = os.getenv("MINIO_SECRET_ACCESS_KEY","")
minio_milvus_bucket = os.getenv("MINIO_SECRET_ACCESS_KEY","")


class Config:
    def __init__(self):
        # 聊天模型
        self.chatmodel_base_url = base_url
        self.api_key = api_key
        self.chatmodel = chat_model
        # 编码模型
        self.embedding_base_url = "http://192.168.18.237:8007/v1"
        self.embedding = "bge-m3"
        self.extra_body={"chat_template_kwargs": {"enable_thinking": False} }

        # 数据库
        # mysql
        self.mysql_url = mysql_url
        self.mysql_user = mysql_user
        self.mysql_password = mysql_password
        self.mysql_database = mysql_database
        # es
        self.es_url = es_url
        # milvus
        self.milvus_url = milvus_url
        self.minio_address = minio_address
        self.minio_access_key = minio_access_key
        self.minio_access_secert = minio_access_secert
        self.minio_milvus_bucket = minio_milvus_bucket





if __name__ == "__main__":
    config = Config()
    print(config.chatmodel)