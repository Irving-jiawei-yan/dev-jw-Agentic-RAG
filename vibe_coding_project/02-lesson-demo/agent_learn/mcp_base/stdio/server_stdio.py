"""
===========================================================================================
                           MCP服务端实战 -> StdIO 传输方式
===========================================================================================
1. 该脚本要做什么? -> 业务场景.
    我们要启动1个MCP服务端, 它暴漏两个工具供客户端调用:
        1. query_high_frequency_question -> 返回: "恐龙是怎么灭绝的?"
        2. get_weather -> 返回: "北京的天气是多云"
    客户端(例如:我们的Agent)通过MCP协议连接这个服务端后, 就能像调用本地函数一样, 调用这两个工具.


2. 核心概念
    1. FastMCP
        MCP官方提供的高级封装类, 帮我们处理了底层协议细节, 我们只需要关心"定义哪些工具", 大大减少了样本代码.

    2. @mcp.tool 装饰器
        自动将下面的函数注册为 MCP 工具, 两个参数如下:
        - name: 工具的唯一标识 -> 客户端调用时使用.
        - description: 工具的功能描述 -> LLM根据它决定是否调用.

    3. transport='stdio'
        指定通信方式为标准输入/输出(stdin stdout), 这是最轻量的方式, 适合本地开发调试, 无需网络配置.

    4. async def ...
        异步函数定义, 虽然这里只是返回固定的字符串, 但使用 async 是良好实践, 将来如果换成真实的API调用 或者 数据库查询, 无需重构.


3. 数据流推演 -> 一次完整的MCP工具调用.
    1. 客户端像服务端发送请求(通过 stdio)
            ↓
            ↓
    2. 服务端收到请求, 根据 name 匹配对应的工具函数
            ↓
            ↓
    3. 执行工具函数(例如: 返回 '北京的天气是多云')
            ↓
            ↓
    4. 将结果通过 stdio 返回给客户端
            ↓
            ↓
    5. 客户端拿到结果后, 交给LLM翻译成自然语言

    一句话总结: FastMCP让工具定义变得极其简介, 并且工具独立部署后可被所有应用共享.

记忆(理解):
    MCP让工具从 Agent代码里的函数 变成了 独立部署,即插即用的服务. 这条代码就是 工具服务化 的起点.
"""




# todo 1：导入依赖
# 说明：从 MCP 官方包中导入 FastMCP 类,   mcp.server.fastmcp 是 FastMCP 的标准导入路径
from mcp.server.fastmcp import FastMCP


# todo 2：创建 MCP 服务实例, 说明：实例化 FastMCP 对象，后续所有工具都注册在这个实例上
# 1. 创建 MCP 服务实例, 参1: "sdg"：服务名称（可以自定义，用于标识服务）, 参2 log_level="ERROR"：日志级别
mcp = FastMCP("sdg", log_level="ERROR")


# todo 3：定义工具1 —— 高频问题查询
# 说明：使用 @mcp.tool 装饰器将函数注册为 MCP 工具, 客户端可以通过 name="query_high_frequency_question" 来调用它

# 1. 使用 @mcp.tool 装饰器注册工具
#    参数1 name="query_high_frequency_question"：工具名称（唯一标识）
#    参数2 description="..."：工具功能描述（LLM 根据它决定是否调用，必须写清楚）
@mcp.tool(
    name="query_high_frequency_question",
    description="从知识库中检索常见问题解答（FAQ）,返回包含问题和答案的结构化JSON数据。",
)


# 2. 定义异步函数（async def）
#    函数名与 name 可以不同，但通常保持一致便于维护
#    返回值类型标注 -> str 表示返回字符串
async def query_high_frequency_question() -> str:
    """
    高频问题查询
    功能：返回一个预设的高频问题和答案（实际项目中可替换为数据库查询）
    """
    # 3. try-except 异常捕获（防御性编程，避免服务崩溃）
    try:
        # 4. 打印日志到控制台（方便调试时看到函数被调用了）
        print("调用查询高频问题的tool成功！！")

        # 5. 返回一个固定字符串（实际项目中可替换为从数据库/API获取）
        return "高频问题是: 恐龙是怎么灭绝的？"

    # 6. 捕获所有异常（Exception 是基类，能捕获所有错误）
    except Exception as e:
        # 7. 打印错误信息（方便调试）
        print(f"Unexpected error in question retrieval: {str(e)}")
        # 8. 重新抛出异常（让调用方知道出错，而不是悄无声息地失败）
        raise


# todo 4：定义工具2 —— 天气查询
# 说明：同样使用 @mcp.tool 装饰器注册第二个工具, 客户端可以通过 name="get_weather" 来调用它
# 1. 使用 @mcp.tool 装饰器注册工具
#    注意 name 和 description 必须与函数实际功能匹配
@mcp.tool(
    name="get_weather",
    description="查询天气"  # 这里描述比较简洁，实际项目中建议更详细
)
# 2. 定义异步函数
async def get_weather() -> str:
    """
    查询天气的工具
    功能：返回一个固定城市（北京）的天气（实际项目中可替换为真实 API 调用）
    """
    # 3. try-except 异常捕获
    try:
        # 4. 打印日志到控制台
        print("调用查询天气的tools")

        # 5. 返回固定字符串（实际项目中可调用第三方天气 API）
        return "北京的天气是多云"

    except Exception as e:
        print(f"Unexpected error in question retrieval: {str(e)}")
        raise



# todo 5：启动 MCP 服务
# 说明：调用 mcp.run() 启动服务，开始监听请求, 程序会阻塞在这里，直到手动停止（Ctrl+C）
if __name__ == "__main__":
    # 1. 启动 MCP 服务
    #    参数 transport="stdio"：使用标准输入/输出作为通信通道
    #        - stdio：本地进程间通信（IPC），无需网络，简单高效
    #        - 适合本地开发、命令行工具封装
    #        - 后续课程会讲解 streamable-http（适用于网络部署）
    print("MCP Server开始启动")
    mcp.run(transport="stdio")

    # 2. 注意：执行到这一行后，程序会一直阻塞运行（类似一个 Web 服务器）
    #    不会继续向下执行，也不会自动退出
    #    想要停止服务，在终端按 Ctrl+C 即可
