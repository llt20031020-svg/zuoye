# rb_test — 钉钉办公 DeepAgent

用 DeepAgent 通过自然语言调用钉钉待办、公告接口，并为每个员工维护独立的长期记忆。

## 文件

| 文件 | 作用 |
|---|---|
| `union_acctoken.py` | 钉钉接口封装（底层 HTTP 调用） |
| `dingtalk_tool.py` | 把接口收拢成一个 `dingtalk_api` 工具 |
| `employee_memory.py` | 员工长期记忆（LangGraph SqliteStore + bge-small 语义检索） |
| `deep_agent.py` | DeepAgent 主入口（CLI / 交互模式） |
| `message_queue.py` | Redis Streams 任务队列 + Pub/Sub 广播 |
| `worker.py` | 队列消费者：运行 Agent 并回复/广播 |
| `DingWebServer.py` | 钉钉回调服务（入队后立即 ACK） |
| `docker-compose.yml` | 本地 Redis 服务 |

## 环境变量

`.env` 里保存密钥：

```dotenv
DINGDING_ID=...
DINGDING_SECRET=...
DINGDING_ADMIN_USERID=400039432426094161   # 可选，默认就是该值
OLLAMA_MODEL=qwen3:4b                      # 可选
OLLAMA_BASE_URL=http://127.0.0.1:11434     # 可选
CHAT_USER_ID=400039432426094161            # 可选，当前聊天员工
MEMORY_DB_PATH=data/memory.db              # 可选，记忆数据库
EMBEDDING_MODEL_PATH=D:\models\bge-small-zh-v1.5  # 可选

REDIS_URL=redis://127.0.0.1:6379/0          # Redis 消息队列
CHAT_STREAM=chat:inbox                      # 任务流
CHAT_GROUP=chat-workers                     # 消费组
CHAT_EVENTS=chat:events                     # 广播频道
```

## 运行

```powershell
uv sync
uv run python deep_agent.py "列出当前公告"
uv run python deep_agent.py
```

指定当前员工（不指定时默认用管理员 userId）：

```powershell
uv run python deep_agent.py --user 400039432426094161 "我喜欢喝什么？"
```

## 消息队列

```text
钉钉回调 → Redis Streams(chat:inbox) → worker → DeepAgent
                                             ├─ Redis Pub/Sub 广播结果(chat:events)
                                             └─ 用 sessionWebhook 回复钉钉
```

启动 Redis（Docker）：

```powershell
docker compose up -d
```

启动 worker 和钉钉回调服务：

```powershell
uv run python worker.py
uv run python DingWebServer.py
```

也可以用一行代码直接往队列塞一条消息，方便测试：

```powershell
uv run python -c "from message_queue import ChatQueue; ChatQueue().push('400039432426094161', '查询我的待办')"
```

`ChatQueue` 使用 Redis Streams + consumer group 做可靠消费，`broadcast()` 用 Redis Pub/Sub 广播结果。再开一个终端可查看广播：

```powershell
uv run python -c "from message_queue import ChatQueue; [print(e) for e in ChatQueue().listen()]"
```

## 长期记忆

记忆按员工 userId 隔离，保存在 `data/memory.db`，重启后仍然存在：

```text
employee_memory 工具
├─ remember       写入一条长期事实/偏好
├─ recall         按语义检索该员工的记忆
├─ save_profile   更新员工档案（姓名、部门、职位、偏好等）
└─ get_profile    读取员工档案
```

第一次对话可以用自然语言教它记住信息：

```powershell
uv run python deep_agent.py --user 400039432426094161 "记住：我叫张三，在研发部工作，喜欢喝美式咖啡"
```

重新启动后再问：

```powershell
uv run python deep_agent.py --user 400039432426094161 "我喜欢喝什么？我在哪个部门？"
```

启动时会把该员工的档案和最近记忆放进系统提示，回答时还可以再调用 `employee_memory` 检索更早的记忆。

## 钉钉工具动作

`dingtalk_api` 内部根据 `action` 调用 `union_acctoken.py` 的对应函数：

| action | 作用 | params |
|---|---|---|
| `list_todos` | 查询未完成待办 | 无 |
| `create_todo` | 创建待办 | 无 |
| `delete_todo` | 删除待办 | `taskId` |
| `update_todo` | 更新待办 | `taskId` |
| `update_todo_status` | 更新执行者完成状态 | `taskId` |
| `create_todo_card_type` | 创建待办卡片类型 | 无 |
| `list_announcements` | 获取公告 ID 列表 | 无 |
| `create_announcement` | 创建公告 | 无 |
| `get_announcement` | 查询公告详情 | `blackboardId` |
| `update_announcement` | 更新公告 | `blackboardId` |
| `delete_announcement` | 删除公告 | `blackboardId` |
| `get_unionid` | 查询用户 unionId | `userid`（可选） |

例如 Agent 会自动把：

```json
{"action": "get_announcement", "params": {"blackboardId": "xxx"}}
```

解析为 `get_blackboard(accessToken, "xxx", adminUserId)` 调用。

## 资源优化点

- 模型只看到 `dingtalk_api` 和 `employee_memory` 两个工具。
- `accessToken` 缓存到过期前，不会每次调用都重新获取。
- `unionId` 首次需要时查询一次并缓存。
- `accessToken`、`unionId`、`operationUserid` 由工具自动补全，模型只传业务参数。
- 记忆存储在 SQLite 中，不需要每次把历史对话全部塞进上下文。
- 钉钉回调只负责入队并立即 ACK，Agent 调用交给 worker 异步处理。
- 任务消息用 Redis Streams 持久化，支持启动多个 worker 横向扩展。
