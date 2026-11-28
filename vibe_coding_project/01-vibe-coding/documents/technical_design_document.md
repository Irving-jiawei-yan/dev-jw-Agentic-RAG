# 黑马程序员智能问答系统 — 技术设计文档

## 1. 系统概述

### 1.1 技术目标

| 指标 | 目标值 |
|------|--------|
| 页面加载时间 | < 2s |
| 简单问题回答延迟 | < 2s |
| 复杂问题回答延迟 | < 5s |
| 问题理解准确率 | > 85% |
| 会话创建延迟 | 无感知（< 200ms） |

### 1.2 技术栈总览

| 层级 | 技术选型 | 说明 |
|------|----------|------|
| 前端 | 原生 HTML + CSS + JavaScript | FastAPI 直接托管静态文件，零构建 |
| 后端 | Python FastAPI | 异步高性能，天然支持 SSE 流式输出 |
| 向量检索 | Milvus 2.4+ | 向量相似度检索，支撑 RAG 核心流程 |
| 关系存储 | MySQL 8.0 | 学科知识图谱数据 (`subjects_kg`) |
| 缓存/会话 | Redis 7.x | 会话管理、对话历史、热点缓存 |
| LLM | Qwen 3.6 (DashScope) | 通过 OpenAI 兼容接口调用 |
| 检索策略 | 父子分块 (Parent-Child Chunking) | 子块检索 + 父块上下文返回 |

---

## 2. 系统架构

```
┌─────────────────────────────────────────────────────────┐
│              前端 (HTML + CSS + JS)                       │
│              FastAPI StaticFiles 托管                     │
│  ┌──────────┐  ┌──────────┐  ┌───────────────────────┐  │
│  │ 首页/问答 │  │ 会话管理 │  │ 学科选择 / 状态监控    │  │
│  └────┬─────┘  └────┬─────┘  └───────────┬───────────┘  │
│       └──────────────┴───────────────────┘              │
│                         │ Fetch / SSE                    │
└─────────────────────────┼───────────────────────────────┘
                          ▼
┌─────────────────────────────────────────────────────────┐
│                   后端 (FastAPI)                          │
│  ┌────────────┐  ┌──────────────┐  ┌─────────────────┐  │
│  │ API 路由层  │  │ 业务逻辑层     │  │ 中间件/拦截器    │  │
│  │ /api/chat  │  │ ChatService  │  │ 日志             │  │
│  │ /api/session│ │ RetrievalSvc │  │ 异常处理          │  │
│  │ /api/system │ │ SessionSvc   │  │ 健康检查          │  │
│  └─────┬──────┘  └──────┬───────┘  └─────────────────┘  │
│        └────────────────┼───────────────────────────────┘  │
│                         ▼                                  │
│  ┌─────────────────────────────────────────────────────┐  │
│  │                RAG Pipeline                          │  │
│  │  问候识别 → 学科过滤 → 向量检索 → 上下文组装 → LLM   │  │
│  └─────────────────────────────────────────────────────┘  │
└──────────┬──────────────┬──────────────┬─────────────────┘
           ▼              ▼              ▼
     ┌──────────┐  ┌──────────┐  ┌──────────┐
     │  Milvus  │  │  MySQL   │  │  Redis   │
     │ 向量检索  │  │ 知识图谱  │  │ 会话/缓存 │
     └──────────┘  └──────────┘  └──────────┘
```

---

## 3. 核心模块设计

### 3.1 RAG 检索管道

#### 3.1.1 父子分块策略

从 `config.ini` 检索参数出发，文档分块采用 **父子双层分块**：

```
原始文档
  │
  ├── Parent Chunk (size=1200, overlap=50)
  │     │
  │     └── Child Chunk 1 (size=300, overlap=50) → 向量化存入 Milvus
  │     └── Child Chunk 2 (size=300, overlap=50) → 向量化存入 Milvus
  │     └── Child Chunk N ...
  │
  └── Parent Chunk 存储于 MySQL（关联 knowledge_chunks 表）
```

| 参数 | 值 | 说明 |
|------|-----|------|
| `parent_chunk_size` | 1200 | 父块字符数，作为返回给 LLM 的上下文 |
| `child_chunk_size` | 300 | 子块字符数，用于向量化和检索 |
| `chunk_overlap` | 50 | 相邻块重叠字符数，避免边界信息丢失 |
| `retrieval_k` | 10 | Milvus 向量检索 Top-K |
| `candidate_m` | 3 | 最终重排序后保留的候选块数 |

#### 3.1.2 检索流程

```
用户问题
  │
  ▼
[1] Embedding 向量化 (调用 DashScope embedding 模型)
  │
  ▼
[2] Milvus 向量检索 → Top-K (k=10) 个子块
  │
  ▼
[3] 通过子块关联查询对应父块 (MySQL: knowledge_chunks)
  │
  ▼
[4] 重排序 / 去重 → 保留 Top-M (m=3) 个父块
  │
  ▼
[5] 组装上下文 + 系统 Prompt → 发送给 LLM
```

#### 3.1.3 Milvus 集合设计

基于 `config.ini` 的 Milvus 配置：

| 配置项 | 值 |
|--------|-----|
| host | localhost |
| port | 19530 |
| database | itcast |
| collection | edurag_bj29 |

**Schema 定义：**

| 字段名 | 类型 | 说明 |
|--------|------|------|
| `id` | INT64 (Primary Key) | 子块唯一标识 |
| `embedding` | FLOAT_VECTOR (dim=1536) | 子块文本向量 |
| `child_text` | VARCHAR(65535) | 子块文本内容 |
| `parent_id` | INT64 | 关联的父块 ID |
| `subject` | VARCHAR(50) | 学科标签 (ai/java/test/ops/bigdata) |
| `metadata` | JSON | 扩展元数据（来源、章节等） |

**索引策略：**
- `embedding` 字段建立 `IVF_FLAT` 索引，`nlist=1024`
- `subject` 字段建立标量索引（Inverted Index），支持学科过滤检索

### 3.2 会话管理模块

#### 3.2.1 Redis 数据结构

| 用途 | Key 模式 | 数据结构 | TTL |
|------|----------|----------|-----|
| 会话列表 | `session:user:{user_id}` | List (Session ID) | 30d |
| 对话历史 | `session:{session_id}:messages` | List (JSON string) | 24h |
| 会话元信息 | `session:{session_id}:meta` | Hash | 30d |
| 学科偏好 | `session:{session_id}:subject` | String | 24h |

#### 3.2.2 会话生命周期

```
用户首次访问
  │
  ▼
检查是否存在活跃 Session (Redis)
  │
  ├── 存在 → 加载历史消息
  │
  └── 不存在 → 创建新 Session
        │
        ├── 生成 Session ID (UUID)
        ├── 写入 Redis session:{id}:meta
        └── 添加到用户 Session 列表
```

### 3.3 智能问答模块

#### 3.3.1 请求处理流程

```
POST /api/chat
  │
  ▼
[1] 问候语识别 (规则匹配)
  │
  ├── 是问候语 → 直接返回友好回复（不调用 RAG/LLM）
  │
  └── 非问候语 → 继续
        │
        ▼
[2] 学科过滤
  │
  ├── 用户指定学科 → 从 valid_sources 校验合法性
  │
  └── 未指定 → 全学科检索
        │
        ▼
[3] RAG 检索 (见 3.1.2)
  │
  ▼
[4] Prompt 组装
  │
  ▼
[5] LLM 调用 (DashScope qwen-3.6)
  │
  ├── 即时模式 → 一次性返回完整响应
  │
  └── 流式模式 → SSE 逐步推送 token
```

#### 3.3.2 Prompt 模板

```
系统 Prompt:
你是一个专业的 IT 教育智能助手，服务于黑马程序员的学员。
请基于以下参考信息回答问题。如果参考信息中没有相关内容，
请根据自己的知识回答，并说明"根据现有资料有限..."。

参考信息：
{context_blocks}

学科领域：{subject}

用户问题：{question}
```

#### 3.3.3 LLM 调用配置

| 配置项 | 值 |
|--------|-----|
| model | qwen-3.6 |
| base_url | https://dashscope.aliyuncs.com/compatible-mode/v1 |
| 流式输出 | `stream=True` (SSE) |
| 温度 | 0.7（平衡创造性与准确性） |
| 最大 tokens | 2048 |

### 3.4 MySQL 数据模型

基于 `config.ini`: `database = subjects_kg`

#### 3.4.1 核心表结构

**学科表 (`subject`)**

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `id` | INT | PK, AUTO_INCREMENT | 主键 |
| `name` | VARCHAR(50) | UNIQUE, NOT NULL | 学科名称 |
| `code` | VARCHAR(20) | UNIQUE, NOT NULL | 学科编码 (ai/java/test/ops/bigdata) |
| `status` | TINYINT | DEFAULT 1 | 状态: 1-启用 0-禁用 |
| `created_at` | DATETIME | DEFAULT NOW | 创建时间 |
| `updated_at` | DATETIME | ON UPDATE NOW | 更新时间 |

**知识块表 (`knowledge_chunk`)**

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `id` | BIGINT | PK, AUTO_INCREMENT | 父块唯一标识 |
| `subject_code` | VARCHAR(20) | NOT NULL | 关联学科 |
| `content` | TEXT | NOT NULL | 父块文本内容 (≤1200 chars) |
| `source` | VARCHAR(100) | | 来源文档/章节 |
| `level` | TINYINT | DEFAULT 1 | 知识层级 |
| `created_at` | DATETIME | DEFAULT NOW | 创建时间 |

**对话记录表 (`chat_record`)**

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `id` | BIGINT | PK, AUTO_INCREMENT | 主键 |
| `session_id` | VARCHAR(64) | INDEX, NOT NULL | 会话 ID |
| `user_question` | TEXT | NOT NULL | 用户问题 |
| `assistant_answer` | TEXT | NOT NULL | 助手回答 |
| `subject_code` | VARCHAR(20) | | 学科标签 |
| `response_time_ms` | INT | | 响应耗时（毫秒） |
| `created_at` | DATETIME | DEFAULT NOW | 创建时间 |

---

## 5. API 接口设计

### 5.1 接口总览

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/chat` | 提交问题，即时模式返回 |
| POST | `/api/chat/stream` | 提交问题，SSE 流式返回 |
| POST | `/api/session` | 创建新会话 |
| GET | `/api/session/{id}/messages` | 获取会话历史（分页） |
| DELETE | `/api/session/{id}/messages` | 清除会话历史 |
| GET | `/api/subjects` | 获取学科列表 |
| GET | `/api/health` | 系统健康检查 |

### 5.2 接口详情

#### 5.2.1 即时问答

```
POST /api/chat

Request:
{
  "session_id": "uuid-string",
  "question": "什么是 Python 的装饰器？",
  "subject": "ai"
}

Response (200):
{
  "code": 0,
  "data": {
    "session_id": "uuid-string",
    "answer": "Python 装饰器是...",
    "sources": [
      {
        "parent_id": 1024,
        "subject": "ai",
        "content": "...（摘要）..."
      }
    ],
    "response_time_ms": 1850
  }
}
```

#### 5.2.2 流式问答

```
POST /api/chat/stream

Request: 同即时问答

Response (200, text/event-stream):
event: message
data: {"token": "Python"}

event: message
data: {"token": " 装饰器是"}

event: done
data: {"session_id": "uuid-string", "response_time_ms": 3200}
```

#### 5.2.3 会话管理

```
POST /api/session

Response:
{
  "code": 0,
  "data": {
    "session_id": "new-uuid-string",
    "created_at": "2026-05-19T10:00:00Z"
  }
}

GET /api/session/{id}/messages?offset=0&limit=20

Response:
{
  "code": 0,
  "data": {
    "messages": [
      {"role": "user", "content": "...", "timestamp": "..."},
      {"role": "assistant", "content": "...", "timestamp": "..."}
    ],
    "has_more": true
  }
}
```

#### 5.2.4 系统健康检查

```
GET /api/health

Response:
{
  "code": 0,
  "data": {
    "status": "healthy",
    "components": {
      "milvus": {"status": "connected", "latency_ms": 5},
      "mysql": {"status": "connected", "latency_ms": 2},
      "redis": {"status": "connected", "latency_ms": 1},
      "llm": {"status": "available"}
    }
  }
}
```

#### 5.2.5 学科列表

```
GET /api/subjects

Response:
{
  "code": 0,
  "data": {
    "subjects": [
      {"code": "ai", "name": "人工智能", "status": 1},
      {"code": "java", "name": "Java开发", "status": 1},
      {"code": "test", "name": "测试开发", "status": 1},
      {"code": "ops", "name": "运维", "status": 1},
      {"code": "bigdata", "name": "大数据", "status": 1}
    ]
  }
}
```

---

## 6. 项目结构

```
01-vibe-coding/
├── documents/
│   ├── config.ini                        # 所有组件配置
│   ├── product_requirement_document.md   # 产品需求文档
│   └── technical_design_document.md      # 技术设计文档
├── static/
│   ├── index.html                        # 前端页面
│   ├── style.css                         # 样式
│   └── app.js                            # 前端交互逻辑
├── main.py                               # FastAPI 入口 (静态托管 + API 路由)
├── config.py                             # 读取 config.ini
├── rag.py                                # RAG 核心 (检索 + LLM 调用)
├── session.py                            # 会话管理 (Redis)
├── models.py                             # Pydantic 请求/响应模型
├── requirements.txt                      # Python 依赖
└── logs/
    └── app.log                           # 运行日志
```

---

## 7. 配置说明

所有配置统一从 `documents/config.ini` 读取，按 Section 分组：

### 7.1 配置映射

| Section | 用途 | 加载到 |
|---------|------|--------|
| `[mysql]` | 知识图谱数据存储 | `rag.py` |
| `[redis]` | 会话与缓存管理 | `session.py` |
| `[milvus]` | 向量检索引擎 | `rag.py` |
| `[llm]` | 大语言模型调用 | `rag.py` |
| `[retrieval]` | 分块与检索参数 | `rag.py` |
| `[app]` | 业务配置（学科白名单、客服电话） | `config.py` |
| `[logger]` | 日志输出路径 | `main.py` |

### 7.2 配置加载示例

```python
# config.py
import configparser
import os

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "documents", "config.ini")

config = configparser.ConfigParser()
config.read(CONFIG_PATH, encoding="utf-8")

# 各组件配置
mysql_conf = dict(config["mysql"])
redis_conf = dict(config["redis"])
milvus_conf = dict(config["milvus"])
llm_conf = dict(config["llm"])
retrieval_conf = {k: int(v) for k, v in config["retrieval"].items()}
app_conf = dict(config["app"])
```

---

## 8. 错误处理

### 8.1 统一响应格式

```json
{
  "code": 0,
  "message": "success",
  "data": {}
}
```

### 8.2 错误码定义

| code | 含义 | HTTP 状态码 |
|------|------|-------------|
| 0 | 成功 | 200 |
| 1001 | 会话不存在 | 404 |
| 1002 | 学科不在有效范围内 | 400 |
| 1003 | 问题内容为空 | 400 |
| 2001 | Milvus 检索失败 | 503 |
| 2002 | LLM 调用失败 | 503 |
| 2003 | MySQL 连接异常 | 503 |
| 2004 | Redis 连接异常 | 503 |

---

## 9. 部署架构

```
              ┌──────────────────────────────┐
              │        FastAPI (uvicorn)      │
              │                               │
              │  ┌──────────┐  ┌──────────┐  │
              │  │ 静态文件  │  │ API 路由  │  │
              │  │ /static  │  │  /api/*   │  │
              │  └──────────┘  └────┬─────┘  │
              └─────────────────────┼────────┘
                                    │
                    ┌───────────────┼───────────────┐
                    ▼               ▼               ▼
              ┌──────────┐    ┌──────────┐    ┌──────────┐
              │  Milvus  │    │  MySQL   │    │  Redis   │
              └──────────┘    └──────────┘    └──────────┘
```

### 9.1 依赖服务启动顺序

```
1. MySQL  → 启动知识图谱数据库
2. Redis  → 启动缓存/会话服务
3. Milvus → 启动向量检索服务
4. 数据导入 → 文档分块 + Embedding 入库
5. FastAPI → 启动后端服务 (uvicorn)，同时托管静态前端
```

---

## 10. 日志与监控

### 10.1 日志配置

```python
# 日志路径: config.ini [logger] log_file
# /Users/itheima/Documents/黑马/讲课/就业班/旅游智能体/北京29期/学生端/04-代码/vibe-coding/logs/app.log
```

| 级别 | 记录内容 |
|------|----------|
| INFO | 请求入参、响应耗时、会话操作 |
| WARNING | 学科过滤拦截、LLM 降级 |
| ERROR | 组件连接失败、检索异常 |

### 10.2 性能指标采集

- 每次问答记录 `response_time_ms` 到 `chat_record` 表
- 健康检查接口返回各组件延迟
- 可通过日志分析平均响应时间、P99 延迟