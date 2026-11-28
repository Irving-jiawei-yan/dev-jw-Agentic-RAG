from langchain_community.document_loaders.text import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter


loader = TextLoader(
    "demo_prompt_engineer/data//Python基础语法.txt",
    encoding="utf-8",
)
docs = loader.load()
print(docs)
print(f'docs_len-->{len(docs)}')


splitter = RecursiveCharacterTextSplitter(
    chunk_size=500,     # 分段的最大字符数
    chunk_overlap=50,   # 分段之间允许重叠的字符数
    # 文本分段依据
    separators=["\n\n", "\n", "。", "！", "？", ".", "!", "?", " ", ""],
    # 字符统计依据（函数）
    length_function=len,
)

split_docs = splitter.split_documents(docs)
print(f'split_docs_len-->{len(split_docs)}')
print(split_docs)


