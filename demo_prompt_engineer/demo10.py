from langchain_community.document_loaders.json_loader import JSONLoader


# lodader = JSONLoader(file_path='demo_prompt_engineer/data/stu.json',
#                      jq_schema='.name',
#                      text_content=False,
#                      )

# doc = lodader.load()
# print(f'doc-->{doc}')


lodader = JSONLoader(file_path='demo_prompt_engineer/data/stus.json',
                     jq_schema='.[].name',
                     text_content=False,
                     )

doc = lodader.load()
print(f'doc-->{doc}')


