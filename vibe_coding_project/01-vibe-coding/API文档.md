# 黑马程序员智能问答系统 — API 接口文档

> Base URL: `http://<host>:8080`
> 所有接口均以 `/api` 为前缀。
> 除 SSE 流式接口外，其余接口均返回 JSON，响应格式统一为：

```json
{
  "code": 0,
  "message": "success",
  "data": { ... }
}
```

---

## 1. 问答接口

### 1.1 即时问答

**POST** `/api/chat`

一次性返回完整的 AI 回答。

#### 请求体

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| session_id | string | 是 | 会话 ID，通过「创建会话」接口获取 |
| question | string | 是 | 用户问题内容，不能为空 |
| subject | string | 否 | 学科标签，用于限定检索范围 |

#### 请求示例

```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "question": "什么是 Transformer？",
  "subject": "人工智能"
}
```

#### 响应示例

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "session_id": "550e8400-e29b-41d4-a716-446655440000",
    "answer": "Transformer 是一种基于自注意力机制的深度学习模型...",
    "sources": [
      {
        "parent_id": 101,
        "subject": "人工智能",
        "content": "Transformer 模型的核心是自注意力机制..."
      }
    ],
    "response_time_ms": 1250
  }
}
```

#### 错误码

| HTTP 状态码 | code | message | 说明 |
|-------------|------|---------|------|
| 400 | 1003 | 问题内容不能为空 | 问题为空字符串 |
| 400 | 1002 | 学科 'xxx' 不在有效范围内 | 传入的 subject 非法 |
| 503 | 2001 | 检索服务异常 | Milvus 检索失败 |
| 503 | 2002 | LLM 调用异常 | 大模型调用失败 |

---

### 1.2 流式问答（SSE）

**POST** `/api/chat/stream`

以 Server-Sent Events 流式推送回答片段，适合打字机效果展示。

#### 请求体

与即时问答相同。

#### 响应

`Content-Type: text/event-stream`

事件类型：

| 事件 | 说明 | data 格式 |
|------|------|-----------|
| `message` | 文本片段推送 | `{"token": "当前片段"}` |
| `done` | 流式输出完成 | `{"session_id": "...", "response_time_ms": 1250}` |
| `error` | 流式输出异常 | `{"error": "错误信息"}` |

#### 数据流示例

```
event: message
data: {"token":"Trans"}

event: message
data: {"token":"former"}

event: message
data: {"token":" 是一种"}

event: done
data: {"session_id":"550e8400-e29b-41d4-a716-446655440000","response_time_ms":1250}
```

#### 前端使用示例（JavaScript）

```js
const evtSource = new EventSource('/api/chat/stream'); // 实际需用 fetch + ReadableStream
// 或使用 fetch 方式：
const response = await fetch('/api/chat/stream', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ session_id, question, subject })
});

const reader = response.body.getReader();
const decoder = new TextDecoder();
let answer = '';

while (true) {
  const { done, value } = await reader.read();
  if (done) break;
  const text = decoder.decode(value);
  // 解析 SSE 格式，提取 token 追加到 answer
}
```

---

## 2. 会话管理

### 2.1 创建会话

**POST** `/api/session`

创建一个新的对话会话，返回 session_id。

#### 请求体

无。

#### 响应示例

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "session_id": "550e8400-e29b-41d4-a716-446655440000",
    "created_at": "2026-05-19T10:30:00+00:00"
  }
}
```

---

### 2.2 获取会话历史

**GET** `/api/session/{session_id}/messages`

分页获取指定会话的对话消息列表。

#### 路径参数

| 字段 | 类型 | 说明 |
|------|------|------|
| session_id | string | 会话 ID |

#### 查询参数

| 字段 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| offset | int | 0 | 偏移量，从第几条开始 |
| limit | int | 20 | 每次拉取条数 |

#### 响应示例

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "messages": [
      {
        "role": "user",
        "content": "什么是 Transformer？",
        "timestamp": "2026-05-19T10:30:00+00:00"
      },
      {
        "role": "assistant",
        "content": "Transformer 是一种基于自注意力机制的深度学习模型...",
        "timestamp": "2026-05-19T10:30:01+00:00"
      }
    ],
    "has_more": false
  }
}
```

> `has_more` 为 `true` 表示还有更多历史消息，可增大 `offset` 继续拉取。

---

### 2.3 清除会话历史

**DELETE** `/api/session/{session_id}/messages`

清除指定会话的全部对话记录。

#### 路径参数

| 字段 | 类型 | 说明 |
|------|------|------|
| session_id | string | 会话 ID |

#### 请求体

无。

#### 响应示例

```json
{
  "code": 0,
  "message": "success",
  "data": null
}
```

---

## 3. 学科管理

### 3.1 获取学科列表

**GET** `/api/subjects`

获取所有已启用的学科。

#### 请求体

无。

#### 响应示例

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "subjects": [
      {
        "code": "java",
        "name": "Java 开发",
        "status": 1
      },
      {
        "code": "python",
        "name": "Python 开发",
        "status": 1
      },
      {
        "code": "ai",
        "name": "人工智能",
        "status": 1
      }
    ]
  }
}
```

> `status`: `1` 表示启用，`0` 表示禁用。前端只需展示 `status === 1` 的学科。

---

## 4. 健康检查

### 4.1 系统健康状态

**GET** `/api/health`

返回系统整体状态及各依赖组件的连接情况。

#### 响应示例

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "status": "healthy",
    "components": {
      "mysql": {
        "status": "connected",
        "latency_ms": 5
      },
      "redis": {
        "status": "connected",
        "latency_ms": 2
      },
      "milvus": {
        "status": "connected",
        "latency_ms": 15
      },
      "llm": {
        "status": "available"
      }
    }
  }
}
```

#### 状态值说明

| 整体 status | 含义 |
|-------------|------|
| `healthy` | 所有组件正常 |
| `degraded` | 部分组件异常，但核心服务可用 |
| `unhealthy` | 核心服务不可用 |

---

## 5. 接口总览

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/chat` | 即时问答 |
| POST | `/api/chat/stream` | 流式问答（SSE） |
| POST | `/api/session` | 创建会话 |
| GET | `/api/session/{id}/messages` | 获取会话历史 |
| DELETE | `/api/session/{id}/messages` | 清除会话历史 |
| GET | `/api/subjects` | 学科列表 |
| GET | `/api/health` | 健康检查 |

---

## 6. 前端接入流程建议

```
1. 页面加载 → GET /api/subjects     获取学科下拉列表
2. 用户进入页面 → POST /api/session  创建新会话，拿到 session_id
3. 用户发送问题 → POST /api/chat 或 /api/chat/stream
   - 即时模式：等待完整回答后展示
   - 流式模式：边收边展示，打字机效果
4. 查看历史 → GET /api/session/{id}/messages?offset=0&limit=20
5. 清空对话 → DELETE /api/session/{id}/messages
```