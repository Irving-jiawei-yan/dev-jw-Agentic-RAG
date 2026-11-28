"""
================================================================================
                    A2A 协议实战 - A2AClient（代理客户端）
================================================================================
1. 本节要做什么？
    演示如何使用 python_a2a 包中的 A2AClient 类，构建一个 A2A 客户端，
    向已部署的 A2A 服务端（TicketAgentServer）发送任务请求并获取结果。

    这是 A2A 协议中 Client Agent 的“标准实现方式”——
    通过 A2AClient 与 Server Agent 进行通信，无需手动处理 HTTP 请求和 A2A 协议细节。

2. 核心概念：A2AClient 是什么？
    A2AClient 是 python_a2a 包提供的客户端类，用于与 A2A 服务端进行通信。
    它封装了 A2A 协议的请求构建、发送和响应解析，让开发者只需关注业务逻辑。

    通俗理解：
        - 你要去一家餐厅（Server Agent）点餐，
        - A2AClient 就是你手中的“点餐平板”，
        - 你对着平板说话（调用 ask），平板自动将你的需求转换成服务员能听懂的语言。

    类比：
        - requests 库：通用的 HTTP 客户端，需要手动构造请求体
        - A2AClient：专用的 A2A 客户端，自动按 A2A 协议格式构造请求和解析响应

3. 核心方法：ask()
    ask(text) 是 A2AClient 最常用的方法，用于向 Server Agent 发送文本请求。
    工作流程：
        ① 将文本封装为 A2A 协议的 Message 对象
        ② 将 Message 放入 Task 对象中
        ③ 向 Server Agent 的 URL 发送 HTTP POST 请求（路径为 /a2a）
        ④ 接收并解析响应，提取 Artifacts 中的结果文本
        ⑤ 返回结果文本给调用者

4. 与 Server Agent 的协作关系
    | 组件               | 角色                           | 本示例中的具体体现                 |
    |-------------------|-------------------------------|----------------------------------|
    | A2AServer         | 服务端基础设施                   | TicketAgentServer（端口 5010）    |
    | A2AClient         | 客户端通信工具                   | ticket_client                    |
    | ask()             | 发起请求的方法                   | 发送订票请求                      |
    | Artifacts         | 服务端返回的结果载体             | 响应被解析后返回给调用者           |

5. 运行前提
    本客户端需要与之前部署的 A2A 服务端配合使用。
    请确保 TicketAgentServer 已启动并运行在 http://127.0.0.1:5010。

    Server Agent 的 handle_task 方法会解析 query 中的“出发地”和“目的地”，
    如果都包含则返回预订成功信息，否则返回提示。

6. 代码执行流程（完整）
    ① 创建 A2AClient 实例，传入服务端 URL
    ② 调用 ask() 方法，传入查询文本
    ③ A2AClient 自动构建 A2A 协议请求，发送到服务端
    ④ 服务端接收请求，调用 handle_task 处理
    ⑤ 服务端返回包含 Artifacts 的响应
    ⑥ A2AClient 解析响应，提取结果文本
    ⑦ 打印结果

================================================================================
"""


# todo 1：导入依赖
# 说明：从 python_a2a 包中导入 A2AClient 类
#       A2AClient 是 A2A 协议的标准客户端实现，用于与 A2A Server 通信
import asyncio
from python_a2a import A2AClient


# todo 2：创建 A2AClient 实例
# 说明：实例化一个 A2AClient，指向目标 Server Agent 的 URL
#       类似于创建一个“连接到餐厅点餐系统”的客户端

def main():
    # 1. 创建 A2AClient 实例
    #    参数传入 Server Agent 的 URL 地址（需与 AgentCard 中的 url 一致）
    ticket_client = A2AClient("http://127.0.0.1:5010")

    # 2. 构造查询文本
    #    注意：这里故意使用了“成都到成都”作为演示，
    #    服务端会判断“上海”和“北京”关键字，因此会返回提示信息。
    ticket_query = "预订一张从成都到成都的火车票"
    # ticket_query = "预订一张从北京到上海的火车票"

    # 3. 打印请求日志
    print(f"[主控客户端日志]预订票务 -> '{ticket_query}'")

    # 4. 调用 ask() 方法发送请求
    #    ask() 方法会同步阻塞等待，直到 Server Agent 返回响应
    #    返回结果为 Server Agent 返回的 Artifacts 文本内容
    ticket_result = ticket_client.ask(ticket_query)

    # 5. 打印结果
    print(f"[主控客户端日志] 收到票务预订结果: {ticket_result}")


# todo 3：程序入口
# 说明：调用 main() 函数，执行客户端流程
#       注意：由于 ask() 是同步方法，这里不需要使用 asyncio
if __name__ == "__main__":
    main()


"""
================================================================================
补充说明：运行方式与常见问题
================================================================================
4. 常见问题：
   Q: 为什么“成都到成都”返回的是提示信息？
   A: 服务端 handle_task 中判断 query 是否包含“上海”和“北京”，
      不包含则返回“请输入明确的出发地和目的地”。这是模拟逻辑，真实场景应调用订票 API。

   Q: ask() 方法是同步还是异步？
   A: ask() 是同步方法，内部使用 requests 库发送 HTTP 请求。
      如果需要异步调用，可以使用 aask() 方法（需配合 asyncio）。

   Q: 如果服务端未启动，会怎样？
   A: 会抛出连接异常（如 ConnectionRefusedError），客户端需要捕获并处理。

   Q: 如何获取更详细的响应信息（如 Task 完整对象）？
   A: 可以使用 send_task() 方法，它返回完整的 Task 对象，包含 status、artifacts 等所有字段。

5. 与 Server Agent 的完整通信流程回顾：
    ┌─────────────────────────────────────────────────────────────────┐
    │                     完整的 A2A 通信流程                        │
    ├─────────────────────────────────────────────────────────────────┤
    │  Client Agent（本文件）  →  A2AClient.ask()                   │
    │          ↓                                                   │
    │  构建 A2A 协议请求（Task + Message）                           │
    │          ↓                                                   │
    │  HTTP POST → http://127.0.0.1:5010/a2a                       │
    │          ↓                                                   │
    │  Server Agent（artifacts_server_demo）接收请求                │
    │          ↓                                                   │
    │  A2AServer 解析请求 → 调用 handle_task(task)                 │
    │          ↓                                                   │
    │  handle_task 处理业务逻辑 → 生成结果 → 设置 Artifacts        │
    │          ↓                                                   │
    │  A2AServer 序列化响应 → HTTP 响应返回                        │
    │          ↓                                                   │
    │  A2AClient 解析响应 → 提取 Artifacts → 返回结果文本          │
    └─────────────────────────────────────────────────────────────────┘
================================================================================
"""