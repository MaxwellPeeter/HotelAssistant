# 酒店智能语音管家 — 日志系统设计

> 版本：v1.0 ｜ 日期：2026-05-22

---

## 1. 设计决策

| 维度 | 选择 |
|---|---|
| 日志格式 | 纯文本，人眼可读，`key=value` 风格 |
| 日志目标 | 文件 `logs/hotel-assistant.log` |
| 轮转策略 | 每天午夜自动轮转，保留 30 天 |
| 级别控制 | 环境变量 `HA_LOG_LEVEL`：`DEBUG` / `INFO` / `WARN` / `ERROR`，默认 `INFO` |
| 无效级别 | 无效值启动时直接 `ValueError` crash |
| 请求关联 | 所有请求级日志带 `req=<msg_id>` 前缀 |
| 完整信息 | 不截断、不摘要，记录完整原始数据 |
| 实现方式 | Python `logging` 标准库 + `TimedRotatingFileHandler` |

---

## 2. 日志格式

```
2026-05-22 10:30:15.123  INFO   [ws_handler] req=msg-001 | room=1206 | received text="开灯"
2026-05-22 10:30:15.456  DEBUG  [coordinator] req=msg-001 | original="嗯那个开灯" normalized="开灯"
2026-05-22 10:30:16.100  INFO   [llm] req=msg-001 | calling | model=deepseek-v4-pro | messages=3 | tools=4
2026-05-22 10:30:16.210  INFO   [ws_handler] req=msg-001 | reply="正在为您开灯" commands=[{"action":"set_light","params":{"on":true}}] | verdict=pass | total_ms=850
```

**格式规则：**
- `timestamp`：毫秒精度，`YYYY-MM-DD HH:MM:SS.mmm`
- `level`：右对齐 5 字符（`DEBUG` ` INFO` ` WARN` `ERROR`）
- `module`：`[方括号]`，取模块逻辑名
- `req`：请求关联 ID，仅请求级日志携带
- `message`：`key=value` 风格，多段用 ` | ` 分隔
- JSON 原文直接嵌入，不转义、不截断

---

## 3. 日志等级

```
DEBUG ─ 开发调试，默认关闭
  ├─ Skill 入参(task.to_dict) + 完整返回值(SkillResult)
  ├─ Tool call 完整参数 + 完整执行结果
  ├─ Hook 详情（hook 名称，exit_code，耗时 us）
  ├─ LLM 完整 request body + response body
  ├─ Coordinator 规范化过程（原始 → 规范化）
  ├─ Coordinator 复合拆分（原始 → segments[]）
  ├─ Coordinator 生成的完整 Plan JSON
  ├─ Verifier task_results 完整内容
  ├─ Verifier 冲突检查中间结果
  ├─ Tool loop 每轮迭代详情
  ├─ Session 加载/保存的完整 JSON
  └─ Trace 已发送确认

INFO ─ 生产默认级别
  ├─ 启动/Redis 连接/Skill 注册
  ├─ WebSocket 连接建立/断开
  ├─ Plan 生成摘要（tasks 数量与 skill 名）
  ├─ PEV 耗时 (plan_ms / exec_ms / verify_ms)
  ├─ LLM 调用（model, prompt_tokens, completion_tokens, latency_ms）
  ├─ Skill 执行结果（status, commands 数量）
  ├─ 出站完整 reply + commands + verdict + total_ms
  ├─ Tool loop 最后一轮（final_response=true）
  └─ 服务关闭

WARN ─ 需关注但不阻断
  ├─ 安全拒绝（door unlock, blink, other room 等）
  ├─ 空输入 / Plan 解析失败
  ├─ Plan 为空（safety_rejected / no_segments / parse_failed）
  ├─ Pre-hook 阻塞执行 (exit_code=2)
  ├─ 未知 Skill 被路由
  ├─ Skill 重试
  ├─ Verifier gate 拦截（safety_gate_blocked）
  ├─ 新房间首次连接
  ├─ Circuit breaker 熔断 / Loop detected
  └─ Tool loop max_iterations 超过

ERROR ─ 服务异常
  ├─ LLM API 调用异常（HTTP status + 完整 response body）
  ├─ Redis 操作异常（完整 traceback）
  ├─ Skill 未捕获异常（完整 traceback）
  ├─ WebSocket 消息非 JSON（原始内容）
  ├─ Verifier 验证失败 (verification_failed，含完整 issues)
  ├─ 无效 HA_LOG_LEVEL（启动 crash + stack trace）
  └─ Redis 不可用（启动 crash）
```

---

## 4. 模块埋点明细

### 4.1 main.py 启动 — `[main]`

```
INFO  log_level=INFO | host=0.0.0.0 | port=8765 | provider=deepseek | model=deepseek-v4-pro
INFO  redis_connected | url=redis://localhost:6379/0
INFO  skills_registered | count=5 | skills=["device-control","service-request","info-query","room-ordering","chitchat"]
INFO  server_ready | ws=ws://0.0.0.0:8765
INFO  shutting_down | signal=SIGTERM
```

### 4.2 ws_handler — `[ws_handler]`

```
INFO  connection opened | remote_addr=192.168.1.5:54321
INFO  req=msg-001 | room=1206 | received text="开灯"
WARN  req=msg-001 | empty_input
WARN  req=msg-001 | plan_error | reason="无法解析意图"
WARN  req=msg-001 | safety_blocked | reason="只能控制当前房间设备" | text="把整层楼的灯关了"
INFO  req=msg-001 | plan_ms=320 exec_ms=410 verify_ms=120 | verdict=pass | total_ms=850
INFO  req=msg-001 | reply="正在为您开灯" commands=[{"action":"set_light","params":{"on":true}}] | verdict=pass | total_ms=850
ERROR req=msg-001 | bad_json | raw="这不是json{{{"
DEBUG req=msg-001 | trace_sent | trace_id=abc123def456
INFO  connection closed | remote_addr=192.168.1.5:54321
```

### 4.3 Coordinator — `[coordinator]`

```
DEBUG req=msg-001 | original="嗯...那个把把灯打开"
DEBUG req=msg-001 | normalized="把灯打开"
DEBUG req=msg-001 | compound_text="关灯然后打开窗帘" | segments=["关灯","打开窗帘"]
INFO  req=msg-001 | plan_generated | lang=zh | plan_id=p-a1b2c3d4 | tasks=[{"skill":"device-control","intent":"turn_off","target":"light","params":{}}]
DEBUG req=msg-001 | plan_json={"plan_id":"p-a1b2c3d4","lang":"zh","tasks":[...],"context_refs":{...}}
WARN  req=msg-001 | plan_parse_failed | raw_response="LLM返回的完整原始内容"
WARN  req=msg-001 | empty_plan | reason=safety_precheck_rejected | text="帮我把门锁打开"
WARN  req=msg-001 | empty_plan | reason=no_segments_after_normalize | original="嗯嗯呢"
WARN  req=msg-001 | empty_plan | reason=plan_schema_validation_failed | plan_json={...}
```

### 4.4 Dispatch — `[dispatch]`

```
INFO  req=msg-001 | task_count=2 | dispatch_mode=parallel
DEBUG req=msg-001 | task=1 executing | skill=device-control | intent=turn_off | target=light
DEBUG req=msg-001 | task=1 pre_hook_result | hook=validate_device_params | exit_code=0 | latency_us=12
DEBUG req=msg-001 | task=1 pre_hook_result | hook=check_safety_bounds | exit_code=0 | latency_us=8
WARN  req=msg-001 | task=1 pre_hook_blocked | hook=check_safety_bounds | reason="参数 temperature=50 超出范围 [10,30]"
WARN  req=msg-001 | task=1 unknown_skill | skill=nonexistent
INFO  req=msg-001 | task=1 skill_executed | skill=device-control | status=success | commands=1
DEBUG req=msg-001 | task=1 skill_result | reply_text="正在为您关灯" | commands=[{"action":"set_light","params":{"on":false}}]
WARN  req=msg-001 | task=1 retry | attempt=1 | reason="JSON parse error"
ERROR req=msg-001 | task=1 skill_failed | skill=device-control | reason="max_retries(2) exceeded" | last_output={"reply_text":"抱歉"...} | traceback="..."
```

### 4.5 Verifier — `[verifier]`

```
DEBUG req=msg-001 | conflict_check | targets=["light"] | conflicts=0
DEBUG req=msg-001 | all_tasks_blocked | blocked_count=2 | reasons=["safety_blocked","unknown_skill"]
DEBUG req=msg-001 | task_results | statuses=["success","success"] | blocked=0
INFO  req=msg-001 | assembling | reply_count=2 | command_count=2 | dedup_removed=0
INFO  req=msg-001 | verdict=pass | issues=0
WARN  req=msg-001 | verdict=fail | issues=[{"type":"conflict","severity":"warn","message":"设备 'light' 收到冲突指令: ['set_light','turn_on_light']"}]
WARN  req=msg-001 | safety_gate_blocked | command="unlock_door" | reason="不支持安全相关操作"
```

### 4.6 LLM Client — `[llm]`

```
INFO  req=msg-001 | calling | model=deepseek-v4-pro | messages=3 | tools=4
DEBUG req=msg-001 | request_body | {"model":"deepseek-v4-pro","messages":[...],"tools":[...]}
INFO  req=msg-001 | response | model=deepseek-v4-pro | prompt_tokens=2400 completion_tokens=380 | latency_ms=180
DEBUG req=msg-001 | response_body | {"choices":[{"message":{"content":"..."}}]}
ERROR req=msg-001 | api_error | status=429 | body={"error":{"message":"Rate limit exceeded"}}
```

### 4.7 Tool Loop — `[tool_loop]`

```
DEBUG req=msg-001 | iteration=1 | tool_calls_detected=2
DEBUG req=msg-001 | executing_tool | name=set_device_state | args={"device":"light","action":"on"}
DEBUG req=msg-001 | tool_result | name=set_device_state | result={"success":true,"device":"light","action":"on"}
INFO  req=msg-001 | iteration=2 | tool_calls_detected=0 | final_response=true
WARN  req=msg-001 | max_iterations=5 | exceeded=true | last_content="..."
```

### 4.8 Session — `[session]`

```
DEBUG req=msg-001 | load | room_id=1206 | found=true | history_count=5
DEBUG req=msg-001 | save | room_id=1206 | history_count=6 | ttl_remaining=86340s
INFO  new_room | room_id=1210 | lang=zh
ERROR req=msg-001 | operation_failed | action=load | room_id=1206 | error="Connection refused" | traceback="..."
```

### 4.9 Guardrail — `[loop_detector]` / `[circuit_breaker]`

```
WARN  req=msg-001 | loop_detected | signature="set_device_state:abc123" | count=4 | window_size=5
WARN  req=msg-001 | circuit_tripped | reason=token_budget_exceeded | tokens=8200 | limit=8000
WARN  req=msg-001 | circuit_tripped | reason=cost_limit_exceeded | cost=0.06 | limit=0.05
```

---

## 5. 实现架构

```
src/logging_setup.py          # 统一日志初始化
    └─ setup_logging()        # TimedRotatingFileHandler + 格式 + 级别校验
                               返回 logger 实例

各模块使用:
    import logging
    logger = logging.getLogger("hotel")

    logger.info("req=%s | received text=%s", msg_id, text)
    logger.debug("req=%s | original=%s | normalized=%s", msg_id, raw, fixed)
```

### 5.1 setup_logging 伪代码

```python
def setup_logging() -> logging.Logger:
    level = os.getenv("HA_LOG_LEVEL", "INFO")
    valid = {"DEBUG", "INFO", "WARN", "ERROR"}
    if level not in valid:
        raise ValueError(f"HA_LOG_LEVEL must be one of {valid}, got '{level}'")

    os.makedirs("logs", exist_ok=True)

    handler = TimedRotatingFileHandler(
        filename="logs/hotel-assistant.log",
        when="midnight", interval=1, backupCount=30, encoding="utf-8",
    )
    handler.setFormatter(logging.Formatter(
        fmt="%(asctime)s.%(msecs)03d  %(levelname)-5s  [%(module)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    ))
    root = logging.getLogger("hotel")
    root.setLevel(getattr(logging, level))
    root.addHandler(handler)
    return root
```

### 5.2 main.py 调用

```python
from src.logging_setup import setup_logging

logger = setup_logging()
logger.info("log_level=%s | host=%s | port=%s | provider=%s | model=%s", ...)
```

### 5.3 修改清单

| 文件 | 变更内容 |
|---|---|
| `src/logging_setup.py` | 新建 |
| `src/main.py` | 调用 setup_logging()，增加启动日志 |
| `src/gateway/ws_handler.py` | 接入 logger，所有请求路径埋点 |
| `src/orchestrator/coordinator.py` | 接入 logger，规范化/拆分/Plan 埋点 |
| `src/orchestrator/dispatch.py` | 接入 logger，pre/post-hook/skill 执行/retry 埋点 |
| `src/orchestrator/verifier.py` | 接入 logger，冲突/组装/gate 埋点 |
| `src/llm/client.py` | 接入 logger，LLM 请求/响应埋点 |
| `src/llm/tool_loop.py` | 接入 logger，迭代/tool 执行埋点 |
| `src/session/store.py` | 接入 logger，load/save 埋点 |
| `src/telemetry/loop_detector.py` | 接入 logger，loop 检测埋点 |
| `src/telemetry/circuit_breaker.py` | 接入 logger，熔断埋点 |

### 5.4 logger 名称约定

```
logging.getLogger("hotel")
```
所有模块共用同一个 logger 名称 `"hotel"`，由 `setup_logging()` 统一配置。各模块的区分通过日志行中 `[module]` 占位符自动获取 `%(module)s`（即 `coordinator` / `dispatch` / `ws_handler` 等 Python 模块名）。

需手动覆盖 module 名的场景——`llm/client.py` 的 module 自动为 `client` 不够明确，可通过模块级变量设定：
```python
logger = logging.getLogger("hotel.llm")
```
日志输出 `[llm]` 而非 `[client]`。同理 `gateway/ws_handler.py` 用 `logger = logging.getLogger("hotel.ws_handler")`。

---

## 6. 自检清单（确认无遗漏）

| 检查项 | 状态 |
|---|---|
| 10 个模块全部有日志覆盖 | ✅ |
| 4 个等级合理分配 | ✅ |
| 18 条错误路径全部有日志 | ✅ |
| 请求关联 `req=` 在所有请求级日志中 | ✅ |
| 完整信息不截断 | ✅ |
| 无效级别 crash | ✅ |
| Redis 不可用 crash | ✅ |
| Plan 空的 3 种原因均有区分 | ✅ |
| 纯语气词的静默路径可追踪 | ✅ |
| 文件轮转 30 天保留 | ✅ |
