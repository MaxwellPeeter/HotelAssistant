# Hotel Assistant — 技术架构文档

> 版本：v0.1.0 ｜ 57 个源文件 · 132 测试 · 43 次提交

---

## 1. 总体架构

```
                        WebSocket :8765
                             │
              ┌──────────────▼──────────────┐
              │      ws_handler.py          │
              │      PEV 管线入口            │
              └──────────────┬──────────────┘
                             │
    ┌────────────────────────┼────────────────────────┐
    │                        │                        │
┌───▼──────────┐   ┌─────────▼────────┐   ┌──────────▼─────┐
│ Coordinator  │   │    Dispatcher    │   │   Verifier     │
│ Phase 1:Plan │──▶│  Phase 2:Execute │──▶│ Phase 3:Verify │
│ 意图识别+拆分 │   │  Skill调度+Hooks │   │ 冲突+组装+安全  │
└──────────────┘   └────────┬─────────┘   └────────────────┘
                            │
          ┌─────────────────┼─────────────────┐
          │        │        │        │        │
    ┌─────▼──┐ ┌──▼──┐ ┌───▼──┐ ┌──▼───┐ ┌──▼───┐
    │ device │ │serv │ │ info │ │order │ │chat  │
    │ 8设备   │ │6服务 │ │9设施  │ │4菜单 │ │兜底  │
    │ 4工具   │ │6工具 │ │4工具  │ │9工具 │ │无工具 │
    └────────┘ └─────┘ └──────┘ └──────┘ └──────┘
          │
    ┌─────▼──────────────────────────────────┐
    │         Telemetry 追踪层 (7组件)        │
    │  Tracer → Span → Collector             │
    │  Loop → Circuit → Drift → Hallucination│
    │  → TrajectoryScore                     │
    └────────────────────────────────────────┘
```

**核心设计理念：Harness Engineering**

```
Agent = Model + Harness

Model (LLM)  ── 提供推理能力
Harness       ── 提供可靠性：约束、反馈、门禁、追踪
```

4 层 Harness 结构：

| 层 | 实现 | 职责 |
|---|---|---|
| Layer 4: Orchestration | Coordinator + Dispatch + Verifier | PEV 三阶段，Hook 强制执行 |
| Layer 3: Skill System | 5 Skills + Registry + Tools | 领域能力，progressive disclosure |
| Layer 2: Knowledge | Session Store + Knowledge Base | 状态持久化，上下文记忆 |
| Layer 1: LLM | Client + Adapters + Tool Loop | 模型推理，多 provider 切换 |

---

## 2. PEV 三阶段管线

```
用户输入 (ASR 文本)
        │
        ▼
┌───────────────────────────────────────────────────────────────────┐
│ PHASE 1: PLAN — Coordinator (Lightweight Inferential Agent)       │
│                                                                   │
│  1. ASR 规范化                                                    │
│     ├─ 口吃合并: "把把灯打开" → "把灯打开"                          │
│     ├─ 填充词剥离: "嗯那个开灯吧" → "开灯"                          │
│     ├─ 自我修正: "开空调不对关灯" → "关灯"                          │
│     └─ 同音纠正: "开等" → "开灯" (LLM 上下文判断)                  │
│                                                                   │
│  2. 复合指令拆分 (Computational regex + Inferential LLM)           │
│     "关灯然后把空调调到24度" → ["关灯", "把空调调到24度"]            │
│                                                                   │
│  3. 生成执行 Plan                                                  │
│     {plan_id, tasks: [{skill, intent, target, params}], lang}     │
│                                                                   │
│  Gate P: Plan Schema 校验 + 安全预检                                │
│    - 拒绝: unlock_door, blink_light, 整层楼操作                    │
└───────────────────────────────────────────────────────────────────┘
        │
        ▼
┌───────────────────────────────────────────────────────────────────┐
│ PHASE 2: EXECUTE — Dispatcher (Parallel Task Scheduler)           │
│                                                                   │
│  每个 task → 对应 Skill 执行 (Per-task PEV 微循环):                 │
│                                                                   │
│  ┌─ Pre-Execution Gate (Computational) ──────────────────────┐    │
│  │  ├─ 工具白名单: tool ∈ allowed_tools?                      │    │
│  │  ├─ 参数边界: temp∈[10,30], brightness∈[0,100]            │    │
│  │  ├─ 安全策略: regex deny list                              │    │
│  │  └─ exit 2=阻止, exit 1=警告, exit 0=通过                  │    │
│  └───────────────────────────────────────────────────────────┘    │
│       ↓ pass                                                      │
│  ┌─ Skill Execution (Inferential) ───────────────────────────┐    │
│  │  ├─ 加载 Skill context (prompt + knowledge + tools)        │    │
│  │  ├─ ReAct Tool Loop: LLM ⇄ Tool 迭代执行                  │    │
│  │  └─ 生成 {reply_text, commands[]}                          │    │
│  └───────────────────────────────────────────────────────────┘    │
│       ↓                                                           │
│  ┌─ Post-Execution Gate ─────────────────────────────────────┐    │
│  │  ├─ 输出 schema 校验 (reply_text + commands 结构)           │    │
│  │  ├─ Plan 对齐检查 (执行结果是否符合原始意图)                  │    │
│  │  └─ 不通过 → 结构化错误注入 → 重试 (max 2次)               │    │
│  └───────────────────────────────────────────────────────────┘    │
│                                                                   │
│  调度: 同 Skill 无依赖→并行, 有依赖→串行                           │
└───────────────────────────────────────────────────────────────────┘
        │
        ▼
┌───────────────────────────────────────────────────────────────────┐
│ PHASE 3: VERIFY — Verifier (Lightweight Audit Agent)              │
│                                                                   │
│  1. 跨 task 冲突检测 (Computational)                                │
│     同一设备不能有冲突指令                                          │
│                                                                   │
│  2. Plan 完成度 (Inferential)                                      │
│     Plan 中每个 task 是否有对应输出? 输出是否匹配意图?               │
│                                                                   │
│  3. 输出组装 (Computational)                                        │
│     reply 拼接 + commands 去重排序                                  │
│                                                                   │
│  4. 最终安全门禁 (Gate V, Computational)                            │
│     commands 逐条检查白名单 + 敏感信息过滤                           │
│     不通过 → 错误回注 Phase 1, 重新规划                             │
└───────────────────────────────────────────────────────────────────┘
        │
        ▼
  { reply: "正在帮您关灯，空调调到24度",
    commands: [{action:"set_light",params:{on:false}},
               {action:"set_ac",params:{temperature:24}}] }
```

---

## 3. Skill 系统

### 3.1 Skill 模型

```
每个 Skill = SKILL.md (name + description)  ← progressive disclosure
            + skill.py  (prompt + execute)
            + tools.py  (Tool 定义)
            + hooks_pre.py / hooks_post.py
            + knowledge.py (领域数据)
```

模型通过 `description` 自动选择激活 Skill（LLM 推理，非关键词匹配）。启动时只注入 name+description，使用时才加载完整内容。

### 3.2 5 个 Skill

| Skill | 工具数 | Hooks | 输出 | 覆盖范围 |
|---|---|---|---|---|
| **device-control** | 4 | pre×2 + post×1 | reply + commands | 8 设备 + 5 场景 + 4 房间模式 |
| **service-request** | 6 | pre×1 + post×1 | reply + commands | 6 服务 + 6 配送品 + 闹钟 + 12 报修类型 |
| **info-query** | 4 | post×1 | reply only | 9 设施 + 11 周边 + 天气 + 时间 |
| **room-ordering** | 9 | pre×1 + post×1 | reply + commands | 12 菜品 + 12 饮料 + 3 早餐套餐 |
| **chitchat** | 0 | 无 | reply only | 问候/感谢/闲聊兜底 |

---

## 4. LLM 层

```
LLMClient (模型无关)
  ├── LLMAdapter (Protocol)
  │   ├── DeepSeekAdapter  ← 默认, POST /chat/completions
  │   └── AnthropicAdapter ← POST /v1/messages
  │
  └── ToolLoop (ReAct 模式)
      └── run_tool_loop()
           while iteration < max:
             1. LLM 推理 → 检查 tool_use blocks
             2. 有 tool_use → 执行 tool → 回传 tool_result → continue
             3. 无 tool_use → 返回 final text
```

配置切换：修改 `HA_LLM_*` 环境变量，`main.py` 中无需改代码。

---

## 5. Safety 安全体系

```
三层 Harness 约束:
  Layer 1: Constraint (约束层)
    ├─ Deny list regex (拒绝开门锁/闪烁/蓝牙/跨房间/监控)
    └─ Device param bounds (temp∈[10,30], brightness∈[0,100])

  Layer 2: Feedback (反馈层)
    ├─ Post-hook 结构化纠正信号
    ├─ Plan alignment check
    └─ Verifier safety_gate_blocked

  Layer 3: Quality Gate (门禁层)
    ├─ Pre-hook: 工具白名单 + 参数边界 + 安全策略
    ├─ Post-hook: schema 校验 + 命令参数再次校验
    └─ Gate V: 最终安全检查 (Computational — exit 2 硬阻止)
```

**核心原则：** Hooks 保证执行（prompts 不能保证）。exit code 2 阻止操作，模型无法绕过。

---

## 6. Telemetry 追踪层

```
请求进入
    │
    ▼
Tracer.start_trace(room_id, lang)
    │
    ├── Span[AGENT] phase:plan    ─── Coordinator 事件
    │   ├─ Span[GUARDRAIL] ASR correction
    │   ├─ Span[LLM] intent_planning
    │   └─ Span[GUARDRAIL] gate_p
    │
    ├── Span[AGENT] phase:execute ─── Dispatcher 事件
    │   ├─ Span[AGENT] task:device
    │   │   ├─ Span[GUARDRAIL] pre_hook
    │   │   ├─ Span[LLM] skill_reasoning
    │   │   ├─ Span[TOOL] set_device_state
    │   │   └─ Span[EVALUATOR] plan_alignment
    │   └─ Span[AGENT] task:service ...
    │
    ├── Span[AGENT] phase:verify  ─── Verifier 事件
    │   ├─ Span[GUARDRAIL] conflict_check
    │   ├─ Span[EVALUATOR] plan_completion
    │   └─ Span[GUARDRAIL] gate_v
    │
    ▼
Tracer.finish_trace() → completed traces → WebSocket 推送 "trace" 消息
```

**7 个 Telemetry 组件：**

| 组件 | 类型 | 功能 |
|---|---|---|
| `tracer.py` | Infra | Trace 生命周期管理，层级 span 嵌套 |
| `span.py` | Data | Span 数据模型 (7 种 SpanKind) |
| `collector.py` | Infra | PEV 事件收集器 |
| `loop_detector.py` | Guardrail | 滑动窗口检测重复 tool call |
| `circuit_breaker.py` | Guardrail | Token/Cost/Call 四维熔断 |
| `drift_monitor.py` | Eval | Jaccard 语义漂移检测 |
| `hallucination_trace.py` | Audit | Tool 原始输出 vs LLM 解读对比 |
| `trajectory_score.py` | Eval | 5 维加权轨迹质量评分 |

---

## 7. Session & 配置

### Session (Redis)
```
Session: {
  room_id, lang, history[N],
  last_skill, last_target,
  cart, alarms
}
TTL: 24h (可配)
```
支持：省略指代回填、点餐购物车持久化、闹钟持久化。

### 配置 (pydantic-settings)
```
19 项统一配置，HA_ 前缀
分组: Logging | LLM | Redis | Session | WS | Retry | Guardrail
API key: SecretStr (不泄露到日志/console)
.env 文件支持
```

---

## 8. 项目文件清单

```
HotelAssistant/
├── src/
│   ├── main.py                         # 入口
│   ├── config.py                       # 19项统一配置
│   ├── logging_setup.py                # 日志初始化
│   ├── gateway/
│   │   └── ws_handler.py               # WebSocket + PEV管线
│   ├── orchestrator/
│   │   ├── coordinator.py              # Phase 1: Plan
│   │   ├── dispatch.py                 # Phase 2: Execute
│   │   └── verifier.py                 # Phase 3: Verify
│   ├── skills/
│   │   ├── base.py                     # Skill/Tool/Task/Hook 基类
│   │   ├── registry.py                # Skill Registry
│   │   ├── device/                     # 设备控制 (8设备/5场景/4模式)
│   │   ├── service/                    # 服务请求 (6服务/配送/闹钟/报修)
│   │   ├── info/                       # 信息查询 (9设施/11周边)
│   │   ├── ordering/                   # 客房点餐 (4菜单/9工具)
│   │   └── chitchat/                   # 闲聊兜底
│   ├── llm/
│   │   ├── client.py                   # LLM Client (Adapter 模式)
│   │   ├── types.py                    # LLMMessage/LLMResponse 等类型
│   │   ├── tool_loop.py               # ReAct Tool Use 迭代循环
│   │   └── adapters/
│   │       ├── deepseek.py             # DeepSeek V4 (Chat Completions)
│   │       └── anthropic.py            # Claude (Messages API)
│   ├── session/
│   │   └── store.py                    # Redis Session 管理
│   ├── safety/
│   │   ├── rules.py                    # 拒绝列表 + 参数边界
│   │   └── validator.py               # Safety Validator
│   └── telemetry/
│       ├── span.py                     # Span 数据模型 (7 种 SpanKind)
│       ├── tracer.py                   # Trace 生命周期管理
│       ├── collector.py                # PEV 事件收集
│       ├── loop_detector.py            # 循环检测
│       ├── circuit_breaker.py          # 推理熔断
│       ├── drift_monitor.py            # 语义漂移检测
│       ├── hallucination_trace.py      # 幻觉审计追踪
│       └── trajectory_score.py         # 轨迹质量评分
├── web/
│   └── demo.html                       # 调试控制台
├── tests/                              # 22 个测试文件, 132 tests
└── docs/
    ├── PRD.md                          # 产品需求文档
    ├── DEPLOY.md                       # 部署文档
    ├── API.md                          # 对接使用说明
    └── superpowers/
        ├── specs/                      # 设计规格
        └── plans/                      # 实施计划
```

## 9. 测试覆盖

| 模块 | 测试文件 | 覆盖要点 |
|---|---|---|
| config | test_config.py | 默认值、env前缀、SecretStr |
| logging | test_logging.py | 参数设置、级别校验、handler类型 |
| llm | test_llm_client.py, test_deepseek_adapter.py, test_anthropic_adapter.py, test_tool_loop.py | Client接口、adapter格式化、ReAct循环 |
| session | test_session_store.py | CRUD、序列化、TTL |
| safety | test_safety_validator.py | 拒绝列表、参数边界 |
| skills | test_skill_registry.py, test_device_skill.py, test_service_skill.py, test_info_skill.py, test_ordering_skill.py, test_chitchat_skill.py | 注册、tools、hooks、执行 |
| orchestrator | test_coordinator.py, test_dispatch.py, test_verifier.py | Plan生成、Skill调度、验证组装 |
| gateway | test_ws_handler.py | Session创建、消息格式 |
| telemetry | test_loop_detector.py, test_circuit_breaker.py, test_drift_monitor.py, test_hallucination_trace.py, test_trajectory_score.py | 检测逻辑、评分计算 |
| integration | test_integration.py | 端到端PEV管线 |

**132 个测试，全部通过。**
