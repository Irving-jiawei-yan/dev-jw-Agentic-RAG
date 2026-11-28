"""
===========================================================================================
                           MCP服务端实战 -> python_a2a包 + FastAPI
===========================================================================================
1. 该脚本要做什么? -> 业务场景.
    使用 python_a2a包的 MCPClient类, 连接上一节的服务端(server_a2a.py)
    直接调用其暴漏的两个工具:
        1. query_high_frequency_question -> 返回高频问题
        2. get_weather -> 获取天气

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

5. 核心优势
    1. MCPClient 封装了底层会话管理, 使用更加简单.
    2. 无需手动管理read/write 流 和 会话生命周期.
    3. 适合快速调用 MCP服务的场景.

"""



# todo 1：导入依赖
import asyncio
import logging
from python_a2a.mcp import MCPClient    # python_a2a 提供的 MCP 客户端类


# todo 2：配置日志
# 说明：设置日志级别为 INFO，可以看到工具调用信息
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)   # 获取当前模块的 logger


# todo 3：异步测试函数 test_mcp_tools()
# 说明：连接服务端 → 获取工具列表 → 逐个调用工具

async def test_mcp_tools():
    # 1. 创建 MCP 客户端，指向服务端地址
    #    注意：端口 8010 与 server_a2a.py 中保持一致
    client = MCPClient("http://localhost:8010")

    try:
        # 2. 获取服务端提供的所有工具列表
        tools = await client.get_tools()
        logger.info("可用工具列表：")

        # 3. 遍历打印每个工具的信息
        for tool in tools:
            print(tool)
            logger.info(f"- {tool.get('name', '未知')}: {tool.get('description', '无描述')}")

        # 4. 调用工具1：高频问题查询
        result_qhf = await client.call_tool("query_high_frequency_question")
        logger.info(f"高频问题查询结果：{result_qhf}")

        # 5. 调用工具2：天气查询
        result_weather = await client.call_tool("get_weather")
        logger.info(f"天气查询结果：{result_weather}")

    except Exception as e:
        logger.error(f"MCP 客户端出错：{str(e)}", exc_info=True)
    finally:
        # 6. 关闭客户端连接，释放资源
        await client.close()


# todo 4：主函数
async def main():
    await test_mcp_tools()


# todo 5：程序入口
if __name__ == "__main__":
    asyncio.run(main())

