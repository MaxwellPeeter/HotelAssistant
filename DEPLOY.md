# Hotel Assistant — 部署文档

> 版本：v0.1.0 ｜ 日期：2026-05-22

---

## 1. 系统要求

| 组件 | 最低版本 |
|---|---|
| Python | 3.11+ |
| Conda | 任意版本（虚拟环境 myenv） |
| Redis | 6.0+ |

---

## 2. 环境准备

### 2.1 创建并激活 Conda 环境

```bash
conda create -n myenv python=3.11 -y
conda activate myenv
```

### 2.2 安装依赖

```bash
# 进入项目目录
cd /path/to/HotelAssistant

# 安装运行时依赖
pip install pydantic>=2.0 pydantic-settings>=2.0 redis>=5.0 websockets>=13.0 httpx>=0.27 opentelemetry-api>=1.28 opentelemetry-sdk>=1.28

# 安装开发依赖（含测试框架）
pip install pytest>=8.0 pytest-asyncio>=0.24 fakeredis>=2.24
```

### 2.3 启动 Redis

```bash
# macOS (Homebrew)
brew services start redis

# Linux (systemd)
sudo systemctl start redis

# Docker
docker run -d --name redis -p 6379:6379 redis:7-alpine
```

验证：
```bash
redis-cli ping
# 返回: PONG
```

---

## 3. 配置

### 3.1 环境变量

配置通过 `Settings` 类加载，前缀 `HA_`。默认值见 `src/config.py`。

| 变量 | 默认值 | 说明 |
|---|---|---|
| `HA_LLM_PROVIDER` | `deepseek` | LLM provider（deepseek/anthropic/openai） |
| `HA_LLM_MODEL` | `deepseek-v4-pro` | 模型名称 |
| `HA_LLM_API_KEY` | （已预设） | API Key |
| `HA_LLM_BASE_URL` | 空（使用默认） | 自定义 API 地址 |
| `HA_REDIS_URL` | `redis://localhost:6379/0` | Redis 连接地址 |
| `HA_SESSION_TTL_SECONDS` | `86400`（24小时） | Session 过期时间 |
| `HA_WS_HOST` | `0.0.0.0` | WebSocket 监听地址 |
| `HA_WS_PORT` | `8765` | WebSocket 监听端口 |
| `HA_MAX_RETRIES_PER_TASK` | `2` | Skill 执行最大重试次数 |
| `HA_MAX_TOKENS_PER_REQUEST` | `8000` | 单次请求 Token 上限 |
| `HA_MAX_COST_PER_REQUEST_USD` | `0.05` | 单次请求成本上限（USD） |

### 3.2 修改 API Key

```bash
export HA_LLM_API_KEY="your-key-here"
```

或直接在 `src/config.py` 中修改 `llm_api_key` 默认值。

### 3.3 切换 LLM Provider

**DeepSeek V4（默认）：**
```bash
export HA_LLM_PROVIDER=deepseek
export HA_LLM_MODEL=deepseek-v4-pro
```

**Anthropic Claude：**
```bash
export HA_LLM_PROVIDER=anthropic
export HA_LLM_MODEL=claude-sonnet-4-6
export HA_LLM_API_KEY="your-anthropic-key"
```

在 `src/main.py` 中将 `DeepSeekAdapter` 替换为 `AnthropicAdapter`（需修改代码）。

---

## 4. 启动服务

### 4.1 开发模式

```bash
conda run -n myenv python -m src.main
```

输出：
```
Starting Hotel Assistant on 0.0.0.0:8765
```

### 4.2 生产部署（推荐 systemd）

创建 `/etc/systemd/system/hotel-assistant.service`：

```ini
[Unit]
Description=Hotel Intelligent Voice Assistant
After=network.target redis.service

[Service]
Type=simple
User=hotel
WorkingDirectory=/opt/HotelAssistant
Environment="HA_REDIS_URL=redis://localhost:6379/0"
Environment="HA_WS_PORT=8765"
ExecStart=/opt/anaconda3/envs/myenv/bin/python -m src.main
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
```

启动：
```bash
sudo systemctl daemon-reload
sudo systemctl enable hotel-assistant
sudo systemctl start hotel-assistant
```

### 4.3 Docker（可选）

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY src/ src/
EXPOSE 8765
CMD ["python", "-m", "src.main"]
```

```bash
docker build -t hotel-assistant .
docker run -d -p 8765:8765 \
  -e HA_REDIS_URL=redis://redis:6379/0 \
  -e HA_LLM_API_KEY=your-key \
  hotel-assistant
```

---

## 5. WebSocket 客户端协议

### 5.1 入站消息（Client → Server）

```json
{
  "type": "message",
  "id": "msg-001",
  "text": "开灯",
  "room_id": "1206"
}
```

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `type` | string | 是 | 固定 `"message"` |
| `id` | string | 是 | 消息 ID，响应中回传 |
| `text` | string | 是 | ASR 转写的住客语音文本 |
| `room_id` | string | 是 | 房间号（首次连接时指定） |

### 5.2 出站消息 — 成功（Server → Client）

```json
{
  "type": "response",
  "id": "msg-001",
  "reply": "正在为您开灯",
  "lang": "zh",
  "commands": [
    {"action": "set_light", "params": {"on": true}}
  ],
  "plan_id": "p-a1b2c3d4e5f6",
  "elapsed_ms": 850
}
```

### 5.3 出站消息 — 错误（Server → Client）

```json
{
  "type": "error",
  "id": "msg-001",
  "reply": "抱歉，只能控制当前房间的设备",
  "reason": "safety_blocked",
  "commands": []
}
```

| reason 值 | 说明 |
|---|---|
| `safety_blocked` | 安全规则拒绝 |
| `plan_error` | 意图理解失败 |
| `verification_failed` | 输出验证未通过 |
| `bad_json` | 消息格式错误 |
| `empty_input` | 空输入 |

### 5.4 对话示例

```
Client → {"type":"message","id":"1","text":"开灯","room_id":"1206"}
Server ← {"type":"response","id":"1","reply":"正在为您开灯","lang":"zh","commands":[{"action":"set_light","params":{"on":true}}],"plan_id":"p-xxx","elapsed_ms":850}

Client → {"type":"message","id":"2","text":"好热啊","room_id":"1206"}
Server ← {"type":"response","id":"2","reply":"正在帮您调低空调温度","lang":"zh","commands":[{"action":"set_ac","params":{"temperature":24}}],"plan_id":"p-yyy","elapsed_ms":920}

Client → {"type":"message","id":"3","text":"晚安","room_id":"1206"}
Server ← {"type":"response","id":"3","reply":"晚安，祝您好梦","lang":"zh","commands":[{"action":"activate_scene","params":{"scene":"night_mode"}}],"plan_id":"p-zzz","elapsed_ms":780}
```

### 5.5 一个前端测试脚本

```javascript
// test-client.js — 用 Node.js 快速测试
const WebSocket = require('ws');
const ws = new WebSocket('ws://localhost:8765');

ws.on('open', () => {
  ws.send(JSON.stringify({
    type: 'message', id: '1', text: '开灯', room_id: '1206'
  }));
});

ws.on('message', (data) => {
  const response = JSON.parse(data.toString());
  console.log('Reply:', response.reply);
  console.log('Commands:', JSON.stringify(response.commands, null, 2));
  ws.close();
});
```

---

## 6. 测试

### 6.1 运行全部测试

```bash
conda run -n myenv python -m pytest tests/ -v
```

预期：124 tests passed

### 6.2 按模块运行

```bash
# 设备控制 Skill
conda run -n myenv python -m pytest tests/test_device_skill.py -v

# 服务请求 Skill
conda run -n myenv python -m pytest tests/test_service_skill.py -v

# 信息查询 Skill
conda run -n myenv python -m pytest tests/test_info_skill.py -v

# 点餐 Skill
conda run -n myenv python -m pytest tests/test_ordering_skill.py -v

# 集成测试（端到端 PEV 管线）
conda run -n myenv python -m pytest tests/test_integration.py -v

# Telemetry 测试
conda run -n myenv python -m pytest tests/test_loop_detector.py tests/test_circuit_breaker.py tests/test_drift_monitor.py tests/test_hallucination_trace.py tests/test_trajectory_score.py -v
```

### 6.3 测试文件清单

| 文件 | 覆盖范围 |
|---|---|
| `test_config.py` | 配置加载与环境变量 |
| `test_llm_client.py` | LLM Client 接口 |
| `test_deepseek_adapter.py` | DeepSeek V4 适配器 |
| `test_anthropic_adapter.py` | Anthropic 适配器 |
| `test_tool_loop.py` | ReAct 工具调用闭环 |
| `test_session_store.py` | Redis Session 管理 |
| `test_safety_validator.py` | 安全规则与参数校验 |
| `test_skill_registry.py` | Skill 注册与发现 |
| `test_coordinator.py` | Phase 1: Plan 生成 |
| `test_dispatch.py` | Phase 2: Skill 调度 |
| `test_verifier.py` | Phase 3: 验证与组装 |
| `test_device_skill.py` | 设备控制 Skill |
| `test_service_skill.py` | 服务请求 Skill |
| `test_info_skill.py` | 信息查询 Skill |
| `test_ordering_skill.py` | 客房点餐 Skill |
| `test_chitchat_skill.py` | 闲聊 Skill |
| `test_ws_handler.py` | WebSocket 网关 |
| `test_integration.py` | 端到端集成 |
| `test_loop_detector.py` | 循环检测 |
| `test_circuit_breaker.py` | 推理熔断 |
| `test_drift_monitor.py` | 语义漂移检测 |
| `test_hallucination_trace.py` | 幻觉审计追踪 |
| `test_trajectory_score.py` | 轨迹质量评分 |

---

## 7. 系统架构（参考）

```
                    WebSocket :8765
                         │
              ┌──────────▼──────────┐
              │   ws_handler.py     │
              │   PEV 管线入口       │
              └──────────┬──────────┘
                         │
         ┌───────────────┼───────────────┐
         │               │               │
    ┌────▼────┐    ┌─────▼──────┐   ┌───▼──────┐
    │Phase 1  │    │  Phase 2   │   │ Phase 3  │
    │Coordinator│  │  Dispatch  │   │ Verifier │
    │Plan生成  │    │  Skill调度 │   │ 验证组装  │
    └─────────┘    └─────┬──────┘   └──────────┘
                         │
         ┌───────────────┼───────────────┐
         │       │       │       │       │
    ┌────▼──┐ ┌─▼──┐ ┌──▼──┐ ┌─▼───┐ ┌─▼────┐
    │device │ │serv│ │info │ │order│ │chat  │
    │ 设备   │ │服务 │ │信息  │ │点餐  │ │ 闲聊  │
    └───────┘ └────┘ └─────┘ └─────┘ └──────┘
         │
    ┌────▼──────────────────────────────┐
    │     Telemetry 轨迹追踪层           │
    │  Trace/Span → Loop → Circuit      │
    │  → Drift → Hallucination → Score  │
    └───────────────────────────────────┘
```

---

## 8. 项目目录

```
HotelAssistant/
├── src/
│   ├── main.py                  # 入口
│   ├── config.py                # 配置
│   ├── gateway/ws_handler.py    # WebSocket 处理
│   ├── orchestrator/            # PEV 编排层
│   ├── skills/                  # 5 个 Skill
│   │   ├── device/              # 设备控制
│   │   ├── service/             # 服务请求
│   │   ├── info/                # 信息查询
│   │   ├── ordering/            # 客房点餐
│   │   └── chitchat/            # 闲聊
│   ├── llm/                     # LLM Client + Adapters
│   ├── session/store.py          # Redis Session
│   ├── safety/                   # 安全规则
│   └── telemetry/               # 轨迹追踪（7 组件）
├── tests/                       # 22 测试文件，124 tests
├── docs/superpowers/specs/      # 设计文档
├── docs/superpowers/plans/      # 实施计划
├── PRD.md                       # 产品需求文档
├── pyproject.toml               # 项目配置
└── requirements.txt             # 依赖清单
```

---

## 9. 运维

### 健康检查

```bash
# 检查服务是否在监听
ss -tlnp | grep 8765
```

### 日志

当前日志输出到 stdout。使用 journalctl 查看（systemd 部署时）：

```bash
journalctl -u hotel-assistant -f
```

### Redis 监控

```bash
redis-cli keys "session:*"
redis-cli ttl "session:1206"
```

### 停止服务

```bash
# systemd
sudo systemctl stop hotel-assistant

# 直接进程
kill $(lsof -ti:8765)
```
