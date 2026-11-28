# import time

# import streamlit as st
# from agent.react_agent import ReactAgent

# # 标题
# st.title("智扫通机器人智能客服")
# st.divider()

# if "agent" not in st.session_state:
#     st.session_state["agent"] = ReactAgent()

# if "message" not in st.session_state:
#     st.session_state["message"] = []

# for message in st.session_state["message"]:
#     st.chat_message(message["role"]).write(message["content"])

# # 用户输入提示词
# prompt = st.chat_input()

# if prompt:
#     st.chat_message("user").write(prompt)
#     st.session_state["message"].append({"role": "user", "content": prompt})

#     response_messages = []
#     with st.spinner("智能客服思考中..."):
#         res_stream = st.session_state["agent"].execute_stream(prompt)

#         def capture(generator, cache_list):

#             for chunk in generator:
#                 cache_list.append(chunk)

#                 for char in chunk:
#                     time.sleep(0.01)
#                     yield char

#         st.chat_message("assistant").write_stream(capture(res_stream, response_messages))
#         st.session_state["message"].append({"role": "assistant", "content": response_messages[-1]})
#         st.rerun()



import time
import uuid
from typing import Dict, List

from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from agent.react_agent import ReactAgent

app = FastAPI(title="智扫通机器人智能客服后端")

# 模拟 session 存储，等价 st.session_state
# key: session_id(str)
# value: {"agent": ReactAgent, "message": [{"role":"xxx", "content": "xxx"}]}
session_store: Dict[str, dict] = {}


class ChatRequest(BaseModel):
    session_id: str | None = None
    prompt: str


def get_or_create_session(session_id: str | None) -> tuple[str, dict]:
    """等价 st.session_state 初始化逻辑"""
    if session_id is None or session_id not in session_store:
        new_id = str(uuid.uuid4())
        session_store[new_id] = {
            "agent": ReactAgent(),
            "message": []
        }
        return new_id, session_store[new_id]
    return session_id, session_store[session_id]


def stream_generator(agent: ReactAgent, prompt: str, session_data: dict):
    """
    完全复刻你 capture + write_stream 的逻辑
    1. 拿到 agent execute_stream 生成器
    2. 收集所有chunk进response_messages
    3. 逐字符sleep 0.01，yield字符
    4. 流结束后，把user和assistant消息写入session的message列表
    """
    response_messages: List[str] = []
    res_stream = agent.execute_stream(prompt)

    # 先存入用户消息（和st逻辑一致：用户发prompt就记录）
    session_data["message"].append({"role": "user", "content": prompt})

    for chunk in res_stream:
        response_messages.append(chunk)
        for char in chunk:
            time.sleep(0.01)
            # SSE 协议格式：data:xxx\n\n
            yield f"data: {char}\n\n"

    # 流结束，存入assistant完整内容，对应 st.session_state["message"].append(...)
    if response_messages:
        final_resp = response_messages[-1]
        session_data["message"].append({"role": "assistant", "content": final_resp})
    # 流结束标记（前端可以监听）
    yield "data: [DONE]\n\n"


@app.post("/chat/stream")
async def chat_stream(req: ChatRequest):
    session_id, session_data = get_or_create_session(req.session_id)
    agent = session_data["agent"]

    return StreamingResponse(
        stream_generator(agent, req.prompt, session_data),
        media_type="text/event-stream",
        headers={
            "X-Session-Id": session_id
        }
    )


@app.get("/chat/history")
async def get_history(session_id: str):
    """获取会话历史，对应 streamlit 顶部循环渲染 message"""
    if session_id not in session_store:
        return {"history": [], "session_id": session_id}
    return {
        "session_id": session_id,
        "history": session_store[session_id]["message"]
    }


@app.delete("/chat/clear")
async def clear_session(session_id: str):
    """清空会话，可选接口"""
    if session_id in session_store:
        del session_store[session_id]
    return {"msg": "会话已清空", "session_id": session_id}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)