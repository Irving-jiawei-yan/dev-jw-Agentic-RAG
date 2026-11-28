"""
===========================================================================================
                           MCP服务端实战 -> Streamable-HTTP 传输方式
===========================================================================================
1. 该脚本要做什么? -> 业务场景.
    启动1个基于 Streamable-HTTP传输的MCP服务端
    这是MCP规范(2025年-3月26起)推荐的网络传输方式, 用于替代已弃用的SSE.

2. 与 SSE 对比.
    <<<对比维度>>>          <<SSE(已弃用)>>>             <<Streamable-HTTP(推荐)>>>
     通信方向               单向(服务器->客户端)            双向(客户端与服务端均可主动发送)
     传输格式               固定 text/event-stream        任意格式, 更灵活
     标准状态               Deprecated(已过时)            当前推荐

"""


# todo 1：导入依赖
from mcp.server.fastmcp import FastMCP


# todo 2：创建 MCP 服务实例
# 1. 参数说明：
#    - "sdg"：服务名称
#    - log_level="ERROR"：仅输出错误日志
#    - host="127.0.0.1"：监听本地；远程调用改为 "0.0.0.0"
#    - port=8001：监听端口
# mcp = FastMCP("sdg", log_level="ERROR", host="127.0.0.1", port=8001)
mcp = FastMCP("sdg", log_level="ERROR", host="0.0.0.0", port=8001)


# todo 3：定义工具1 —— 高频问题查询
@mcp.tool(
    name="query_high_frequency_question",
    description="从知识库中检索常见问题解答（FAQ）,返回包含问题和答案的结构化JSON数据。",
)
async def query_high_frequency_question() -> str:
    try:
        print("调用查询高频问题的tool成功！！")
        return "高频问题是: 恐龙是怎么灭绝的？"
    except Exception as e:
        print(f"Unexpected error in question retrieval: {str(e)}")
        raise


# todo 4：定义工具2 —— 天气查询
@mcp.tool(
    name="get_weather",
    description="查询天气"
)
async def get_weather() -> str:
    try:
        print("调用查询天气的tools")
        return "北京的天气是多云"
    except Exception as e:
        print(f"Unexpected error in question retrieval: {str(e)}")
        raise


# todo 5：启动服务
def main():
    print("正在启动MCP Streamable服务器...")
    print("服务器将在 http://localhost:8001 上运行")
    print("按 Ctrl+C 停止服务器")
    try:
        # transport="streamable-http" 指明使用最新的双向流式传输
        mcp.run(transport="streamable-http")
    except KeyboardInterrupt:
        print("\n服务器已停止")
    except Exception as e:
        print(f"服务器启动失败: {e}")


if __name__ == "__main__":
    main()
