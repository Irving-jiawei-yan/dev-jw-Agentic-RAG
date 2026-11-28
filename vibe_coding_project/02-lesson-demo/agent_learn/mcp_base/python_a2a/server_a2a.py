"""
===========================================================================================
                           MCP服务端实战 -> python_a2a包 + FastAPI
===========================================================================================
1. 该脚本要做什么? -> 业务场景.
    使用python_a2a包创建MCP服务端, 通过 FastAPI + Uvicorn 提供HTTP服务.
    与之前使用 mcp包的区别:
        - 之前: from mcp.server.fastmcp import FastMCP
        - 现在: from python_a2a.mcp import FastMCP, create_fastapi_app

2. 核心变化
    1. 使用 create_fastapi_app(mcp) 将MCP服务包装成FastAPI应用.
    2. 使用 uvicorn.run() 启动HTTP服务.
    3. 支持更多的部署选项 -> 负载均衡, 反向代理等.

3. 适用场景
    1. 需要将MCP服务嵌入现有 FastAPI项目.
    2. 需要更多的 HTTP中间件 和 路由控制
    3. 使用Uvicorn部署, 支持多 worker 和 高并发.

4. 与 mcp.run() 方式的区别.
    <<<对比维度>>>          <<< mcp.run() 方式>>>         <<<FastAPI + Uvicorn 方式 >>>
       启动方式               mcp.run(transport="xxx")      uvicorn.run(app, ...)
       灵活性                 低(内置配置有限)                高(可以添加中间件, 路由)
       部署场景               简单单机部署                    可集成到现有Web项目


"""

# todo 1：导入依赖
# 说明：从 python_a2a 包导入 MCP 相关模块，而非 mcp 包
import logging
import uvicorn
from python_a2a.mcp import FastMCP             # MCP 核心类
from python_a2a.mcp import create_fastapi_app  # 将 MCP 转为 FastAPI 应用


# todo 2：配置日志
# 说明：配置日志格式，便于调试查看服务端运行状态
#       级别设为 INFO，可以看到服务启动、工具调用等关键信息
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)   # 获取当前模块的 logger


# todo 3：创建 MCP 服务实例
# 说明：使用 python_a2a 包的 FastMCP，参数更丰富
#       包含 name、description、version 等元信息
mcp = FastMCP(
    name="MyMCPTools",           # 1. 服务名称
    description="提供高频问题和天气查询工具",  # 2. 服务描述
    version="1.0.0"              # 3. 版本号
)


# todo 4：定义工具1 —— 高频问题查询
# 说明：与之前版本类似，使用 @mcp.tool 装饰器注册
#       不同点：使用 **kwargs 接收参数，增加通用性

@mcp.tool(
    name="query_high_frequency_question",
    description="获取知识库中的高频问答，返回 JSON 数据",
)
async def query_high_frequency_question(**kwargs) -> str:
    """
    查询高频问题并返回答案
    **kwargs：支持未来扩展参数，当前不需要传参
    返回示例：[{"question_id": 1, "question_text": "恐龙怎么灭绝", ...}]
    """
    try:
        # 1. 打印调用日志（含参数）
        logger.info(f"调用查询高频问题的工具，参数为：{kwargs}")

        # 2. 返回 JSON 格式字符串（实际项目可替换为数据库查询）
        return '{"status": "success", "data": [{"question_id": 1, "question_text": "恐龙是怎么灭绝的？", "answer_text": "可能是小行星撞击", "category": "历史", "frequency_score": 0.9}]}'
    except Exception as e:
        logger.error(f"查询高频问题出错: {str(e)}")
        raise


# todo 5：定义工具2 —— 天气查询
@mcp.tool(
    name="get_weather",
    description="查询天气",
)
async def get_weather(**kwargs) -> str:
    """
    查询天气并返回结果
    **kwargs：支持未来扩展参数，如城市、日期等
    """
    try:
        logger.info(f"调用查询天气的工具，参数为{kwargs}")
        return '{"status": "success", "data": "北京的天气是多云"}'
    except Exception as e:
        logger.error(f"查询天气出错: {str(e)}")
        raise


# todo 6：启动服务器
# 说明：使用 create_fastapi_app 将 MCP 实例转为 FastAPI 应用
#       再通过 uvicorn.run() 启动 HTTP 服务

def start_server():
    """启动 MCP 服务器"""
    # 1. 打印服务信息
    logger.info("=== MCP 服务器信息 ===")
    logger.info(f"名称: {mcp.name}")
    logger.info(f"描述: {mcp.description}")

    # 2. 配置端口
    port = 8010

    # 3. 创建 FastAPI 应用
    #    create_fastapi_app(mcp) 会自动生成 RESTful 风格的端点
    app = create_fastapi_app(mcp)

    # 4. 启动 Uvicorn 服务器
    #    - app：FastAPI 应用实例
    #    - host="0.0.0.0"：允许所有 IP 访问
    #    - port=8010：监听端口
    logger.info(f"启动 MCP 服务器于 http://localhost:{port}")
    uvicorn.run(app, host="0.0.0.0", port=port)


# todo 7：程序入口
if __name__ == "__main__":
    start_server()
