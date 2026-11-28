"""
===========================================================================================
                           MCP服务端实战 -> SSE 传输方式
===========================================================================================
1. 该脚本要做什么? -> 业务场景.
    启动1个基于SSE(Server-Sent Events)传输的 MCP服务端
    与 stdio 方式的核心区别:
        - stdio: 本地进程通信, 客户端自动启动服务端
        - SSE:   基于HTTP的网络通信, 需要手动启动服务端, 客户端远程连接.

2. 核心配置
    host="'0.0.0.0"   允许所有IP访问(远程调用)
    host="127.0.0.1"  仅允许本机访问(本地调试)
    port=8080         监听端口, 确保未被占用

3. 运行方式
    直接运行本脚本, 服务端会启动并监听指定端口.
    客户端通过 HTTP 连接 SSE端点 来调用工具.

4. 与 stdio 版本的对比
    <<<对比维度>>>      <<stdio方式>>>        <<SSE方式>>
      通信方式           标准输入输出            HTTP长连接
      服务端启动         客户端自动启动          需手动启动
      适用场景           本地命令行工具          分布式,远程调用
      网络依赖              无                 需要网络

5. 重要提示
    从MCP规范2025-3-26起, "HTTP + SSE"已被标记为弃用(Deprecated).
    新项目推荐用 "streamable-http" 作为替代方案.

"""

# todo 1：导入依赖
# 说明：从 MCP 官方包中导入 FastMCP 类
from mcp.server.fastmcp import FastMCP


# todo 2：创建 MCP 服务实例
# 说明：配置服务端监听地址和端口

# 1. 参数详解：
#    - "sdg"：服务名称，用于标识
#    - log_level="ERROR"：日志级别，只输出错误信息
#    - host='0.0.0.0'：监听所有网络接口，允许远程访问
#        - 0.0.0.0：允许所有 IP 访问（适用于云服务器、跨机器调用）
#        - 127.0.0.1：仅本机访问（适用于本地调试）
#    - port=8080：监听端口，确保未被其他进程占用
mcp = FastMCP("sdg", log_level="ERROR", host='0.0.0.0', port=8080)


# todo 3：定义工具1 —— 高频问题查询
# 说明：使用 @mcp.tool 装饰器将函数注册为 MCP 工具
#       注意：传输方式（stdio/SSE）与工具逻辑解耦，工具代码完全可复用

# 1. 工具配置
#    - name：工具唯一标识，客户端通过此名称调用
#    - description：功能描述，LLM 根据此判断是否调用
@mcp.tool(
    name="query_high_frequency_question",
    description="从知识库中检索常见问题解答（FAQ）,返回包含问题和答案的结构化JSON数据。",
)
# 2. 工具实现
async def query_high_frequency_question() -> str:
    """
    高频问题查询
    """
    try:
        print("调用查询高频问题的tool成功！！")
        return "高频问题是: 恐龙是怎么灭绝的？"
    except Exception as e:
        print(f"Unexpected error in question retrieval: {str(e)}")
        raise


# todo 4：定义工具2 —— 天气查询
# 说明：同样使用 @mcp.tool 装饰器注册第二个工具

@mcp.tool(
    name="get_weather",
    description="查询天气"
)
async def get_weather() -> str:
    """
    查询天气的tools
    """
    try:
        print("调用查询天气的tools")
        return "北京的天气是多云"
    except Exception as e:
        print(f"Unexpected error in question retrieval: {str(e)}")
        raise


# todo 5：启动 MCP 服务
# 说明：调用 mcp.run() 启动服务，程序会阻塞在这里，直到按 Ctrl+C

if __name__ == "__main__":
    print("MCP Server开始启动")
    print("SSE端点: http://localhost:8080/sse")  # 提示客户端连接地址

    # 1. transport="sse"：指定使用 SSE（Server-Sent Events）传输方式
    #    可选值：
    #    - "stdio"：标准输入输出，本地进程通信
    #    - "sse"：SSE 传输，基于 HTTP 长连接（已弃用）
    #    - "streamable-http"：最新推荐的 HTTP 流式传输
    mcp.run(transport="sse")

