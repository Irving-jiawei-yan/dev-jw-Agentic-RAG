from langchain_community.document_loaders import CSVLoader

loader = CSVLoader(file_path="demo_prompt_engineer/data/stu.csv",
                   encoding="utf-8" )

# data = loader.load()
# print(f'data-->{data}')
# print(f'type-->{type(data)}')

# for i in data:
#     print(i)
#     print(f'type-->{type(i)}')


# 懒加载
data = loader.lazy_load()

for i in data:
    print(i)
    print(f'type-->{type(i)}')