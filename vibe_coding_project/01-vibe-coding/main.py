"""
FastAPI 应用入口。

挂载静态文件 + 注册 API 路由，启动 uvicorn 服务。

启动:
  uvicorn main:app --host 0.0.0.0 --port 8000 --reload

  # 生产环境
  uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from config import cfg
from routes import router
import exceptions

# 日志配置
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理：启动时预热，关闭时清理。"""
    logger.info("EduRAG 智能问答系统启动中...")
    logger.info("  Milvus  : %s:%d / %s / %s", cfg.milvus_host, cfg.milvus_port, cfg.milvus_database, cfg.milvus_collection)
    logger.info("  MySQL   : %s / %s", cfg.mysql_host, cfg.mysql_database)
    logger.info("  Redis   : %s:%d", cfg.redis_host, cfg.redis_port)
    logger.info("  LLM     : %s @ %s", cfg.llm_model, cfg.llm_base_url)
    yield
    logger.info("EduRAG 服务关闭")


app = FastAPI(
    title="黑马程序员智能问答系统",
    description="基于 RAG 的智能问答服务，服务于 IT 培训学员",
    version="1.0.0",
    lifespan=lifespan,
)

# 注册 API 路由
app.include_router(router)

# 挂载静态文件（前端 HTML/CSS/JS）
import os
STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
if os.path.isdir(STATIC_DIR):
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
    # 根路径返回 index.html
    from fastapi.responses import FileResponse

    @app.get("/")
    def index():
        return FileResponse(os.path.join(STATIC_DIR, "index.html"))


# ============ 全局异常处理 ============

@app.exception_handler(exceptions.ChatError)
async def chat_error_handler(request: Request, exc: exceptions.ChatError):
    return JSONResponse(
        status_code=400,
        content={"code": exc.code, "message": exc.message, "data": None},
    )


@app.exception_handler(exceptions.SubjectNotValidError)
async def subject_error_handler(request: Request, exc: exceptions.SubjectNotValidError):
    return JSONResponse(
        status_code=400,
        content={"code": exc.code, "message": exc.message, "data": None},
    )


@app.exception_handler(exceptions.EmptyQuestionError)
async def empty_question_handler(request: Request, exc: exceptions.EmptyQuestionError):
    return JSONResponse(
        status_code=400,
        content={"code": exc.code, "message": exc.message, "data": None},
    )


@app.exception_handler(exceptions.RetrieverError)
async def retriever_error_handler(request: Request, exc: exceptions.RetrieverError):
    return JSONResponse(
        status_code=503,
        content={"code": exc.code, "message": exc.message, "data": None},
    )


@app.exception_handler(exceptions.LLMCallError)
async def llm_error_handler(request: Request, exc: exceptions.LLMCallError):
    return JSONResponse(
        status_code=503,
        content={"code": exc.code, "message": exc.message, "data": None},
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8080, reload=True)
