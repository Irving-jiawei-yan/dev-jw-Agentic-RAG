from langchain_community.document_loaders import PyPDFLoader

# loader = PyPDFLoader(
#     file_path="demo_prompt_engineer/data//pdf1.pdf",   # 文件路径必填
#     mode='page',    # 读取模式，可选page（按页面划分不同Document）和single（单个Document）
#     # password='password', # 文件密码
# )
# i = 0
# for doc in loader.lazy_load():
#     i += 1
#     print(f'doc[{i}]-->{doc}')
#     print('*'*80)


loader = PyPDFLoader(
    file_path="demo_prompt_engineer/data//pdf2.pdf",   # 文件路径必填
    mode='single',    # 读取模式，可选page（按页面划分不同Document）和single（单个Document）
    password='itheima', # 文件密码
)
i = 0
for doc in loader.lazy_load():
    i += 1
    print(f'doc[{i}]-->{doc}')
    print('*'*80)