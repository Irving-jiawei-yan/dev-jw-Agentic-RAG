"""
===========================================================================================
                           MCP 客户端实战 -> Streamable-HTTP / 直接调用 传输方式
===========================================================================================
1. 该脚本要做什么? -> 业务场景.
    编写1个 Streamable-HTTP客户端, 连接远程MCP服务端, 直接调用其工具.
    这个 MCP规范 当前推荐的网络传输方式, 替代已弃用的 SSE.

2. 与 SSE 对比.
    <<<对比维度>>>          <<SSE 客户端(已弃用)>>>                      <<Streamable-HTTP 客户端>>>
      导入模块               mcp.client.sse.sse_client          mcp.client.streamable_http.streamablehttp_client
      连接方式               sse_client(url)                    streamablehttp_client(url)
      连接返回值             (read, write)                       (read, write, 可选的额外信息)
      标准状态               Deprecated(已过时)                   当前推荐

"""



# todo 1：导入依赖
import asyncio
import logging
from langchain_mcp_adapters.tools import load_mcp_tools
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client  # Streamable-HTTP 客户端


# todo 2：配置服务端地址
# 说明：指向 Streamable-HTTP 服务端，默认端点为 /mcp
#       注意：与 SSE 的 /sse 端点不同！
server_url = "http://127.0.0.1:8001/mcp"


# todo 3：全局变量
mcp_client = None


# todo 4：配置日志
# 说明：DEBUG 级别可看到详细连接日志，便于排查问题
# 说明: INFO 级别可看到普通日志，便于查看数据处理过程.
logging.basicConfig(
    level=logging.INFO,
    format='[客户端] %(asctime)s - %(levelname)s - %(message)s'
)


# todo 5：异步主函数 main()
# 说明：连接服务端 → 初始化会话 → 加载工具 → 调用工具

async def main():
    global mcp_client

    logging.info(f"准备连接到 Streamable-HTTP 服务器: {server_url}")

    try:
        # 1. 建立 Streamable-HTTP 连接
        #    返回三个值：(read_stream, write_stream, 可选的额外信息)
        async with streamablehttp_client(server_url) as (read, write, _):
            logging.info("连接已成功建立！")

            # 2. 创建客户端会话
            async with ClientSession(read, write) as session:
                # 3. 握手初始化
                await session.initialize()
                logging.info("会话初始化成功，可以开始调用工具。")

                # 4. 保存 session 到全局变量
                mcp_client = type("MCPClientHolder", (), {"session": session})()

                # 5. 自动发现服务端提供的所有工具
                tools = await load_mcp_tools(session)
                # print(f"tools-->{tools}")

                # 6. 调用工具1：高频问题查询
                logging.info("--> 正在调用工具: query_high_frequency_question")
                response = await session.call_tool("query_high_frequency_question", {})
                print(f"response-->{response}")
                logging.info(f"<-- 收到响应: {response}")

                print("-" * 30)

                # 7. 调用工具2：天气查询
                logging.info("--> 正在调用工具: get_weather")
                response = await session.call_tool("get_weather", {})
                print(f"response-->{response}")
                logging.info(f"<-- 收到响应: {response}")

    except Exception as e:
        logging.error(f"连接或会话初始化时发生错误: {e}", exc_info=True)
        logging.error("请确认服务端脚本已启动并运行在 http://127.0.0.1:8001/mcp")
        raise


# todo 6：程序入口
if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as e:
        logging.error(f"客户端运行失败: {e}", exc_info=True)