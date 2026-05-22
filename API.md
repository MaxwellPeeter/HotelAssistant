# Hotel Assistant — 对外对接使用说明

> 版本：v0.1.0 ｜ 适用于：客房面板 / IoT 网关 / 酒店 PMS 对接开发

---

## 1. 系统概述

本系统是酒店智能语音管家的核心 NLU 管道。对接方只需通过 WebSocket 发送住客的语音转写文本（ASR 输出），系统返回：
- **自然语言回复**（给住客的语音播报文案）
- **结构化执行指令**（给 IoT/PMS 系统的操作命令）

```
客房面板 → [ASR引擎] → 文本 → 【本系统】 → { reply, commands }
                                              ├─ reply → 面板 TTS 播报
                                              └─ commands → IoT 网关 / PMS 执行
```

**WebSocket 地址：** `ws://<host>:8765`

---

## 2. 消息协议

### 2.1 通用信封

所有消息均为 JSON 格式，UTF-8 编码。

### 2.2 入站：Client → Server

```json
{
  "type": "message",
  "id": "msg-20260522-001",
  "text": "开灯",
  "room_id": "1206"
}
```

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `type` | string | 是 | 固定 `"message"` |
| `id` | string | 是 | 消息唯一 ID，响应中回传，建议格式 `msg-{timestamp}-{seq}` |
| `text` | string | 是 | 住客的语音转写文本。支持中/粤/英三语，支持不完美表达（口吃、填充词、同音字错误） |
| `room_id` | string | 是 | 房间号。首次连接时指定，后续消息可省略（同一连接默认同一房间） |

### 2.3 出站 — 成功

```json
{
  "type": "response",
  "id": "msg-20260522-001",
  "reply": "正在为您开灯",
  "lang": "zh",
  "commands": [
    {"action": "set_light", "params": {"on": true}}
  ],
  "plan_id": "p-a1b2c3d4e5f6",
  "elapsed_ms": 850
}
```

| 字段 | 类型 | 说明 |
|---|---|---|
| `type` | string | 固定 `"response"` |
| `id` | string | 对应入站消息的 id |
| `reply` | string | 给住客的语音播报文案。直接送入 TTS 引擎朗读 |
| `lang` | string | 回复语言 `zh` / `yue` / `en` |
| `commands` | array | 结构化执行指令列表。发送给 IoT/PMS 系统执行 |
| `plan_id` | string | 本次请求的内部 Plan ID（用于日志追踪） |
| `elapsed_ms` | int | 本次处理耗时（毫秒） |

### 2.4 出站 — 错误

```json
{
  "type": "error",
  "id": "msg-20260522-001",
  "reply": "抱歉，只能控制当前房间的设备",
  "reason": "safety_blocked",
  "commands": []
}
```

| reason | 说明 | 处理建议 |
|---|---|---|
| `safety_blocked` | 安全规则拒绝（如开门锁、控制其他房间） | 直接播报 reply 给住客 |
| `plan_error` | 意图理解失败 | 播报 reply，提示住客重新表述 |
| `verification_failed` | 内部验证未通过 | 重试或联系运维 |
| `bad_json` | 消息不是合法 JSON | 检查客户端实现 |
| `empty_input` | 空文本输入 | 忽略或提示住客 |

> **注意：** 错误响应中 `commands` 始终为空数组 `[]`。不要尝试执行。

---

## 3. 指令参考（Commands）

系统输出的所有 `commands` 按 Skill 分类。每条 command 包含 `action` 和 `params`。

### 3.1 设备控制（device-control）

#### 3.1.1 灯光 light

```json
{"action": "set_light", "params": {"on": true}}
{"action": "set_light", "params": {"on": false}}
{"action": "set_light", "params": {"brightness": 70}}
{"action": "set_light", "params": {"color": "blue"}}
{"action": "set_light", "params": {"color_temp": "warm"}}
```

#### 3.1.2 空调 ac

```json
{"action": "set_ac", "params": {"on": true}}
{"action": "set_ac", "params": {"on": false}}
{"action": "set_ac", "params": {"temperature": 24}}
{"action": "set_ac", "params": {"mode": "auto"}}
{"action": "set_ac", "params": {"fan_speed": "high"}}
{"action": "set_ac", "params": {"wind_dir": "down"}}
```

**温度范围：** 10°C – 30°C

#### 3.1.3 窗帘 curtain

```json
{"action": "set_curtain", "params": {"open": 100}}
{"action": "set_curtain", "params": {"open": 0}}
{"action": "set_curtain", "params": {"open": 50}}
```

**范围：** 0（全关）– 100（全开）

#### 3.1.4 电视 tv

```json
{"action": "set_tv", "params": {"on": true}}
{"action": "set_tv", "params": {"on": false}}
{"action": "set_tv", "params": {"volume": 30}}
{"action": "set_tv", "params": {"channel": 5}}
{"action": "set_tv", "params": {"mute": true}}
```

**音量范围：** 0 – 100

#### 3.1.5 风扇 fan

```json
{"action": "set_fan", "params": {"on": true}}
{"action": "set_fan", "params": {"on": false}}
{"action": "set_fan", "params": {"speed": "mid"}}
{"action": "set_fan", "params": {"mode": "natural"}}
```

**speed：** `low` / `mid` / `high`  
**mode：** `forward` / `reverse` / `oscillate` / `natural` / `sleep` / `normal`

#### 3.1.6 音箱 speaker

```json
{"action": "set_speaker", "params": {"on": true}}
{"action": "set_speaker", "params": {"on": false}}
{"action": "set_speaker", "params": {"speaker_vol": 50}}
{"action": "set_speaker", "params": {"music_vol": 70}}
{"action": "set_speaker", "params": {"play": true}}
{"action": "set_speaker", "params": {"pause": true}}
{"action": "set_speaker", "params": {"stop": true}}
{"action": "set_speaker", "params": {"prev": true}}
{"action": "set_speaker", "params": {"next": true}}
{"action": "set_speaker", "params": {"mute": true}}
{"action": "set_speaker", "params": {"screen_on": true}}
{"action": "set_speaker", "params": {"screen_off": true}}
```

#### 3.1.7 风扇灯 fan_light

```json
{"action": "set_fan_light", "params": {"on": true}}
{"action": "set_fan_light", "params": {"on": false}}
{"action": "set_fan_light", "params": {"fan_gear": 3}}
{"action": "set_fan_light", "params": {"light_on": true}}
{"action": "set_fan_light", "params": {"light_off": true}}
{"action": "set_fan_light", "params": {"brightness": 80}}
{"action": "set_fan_light", "params": {"color_temp": "warm"}}
```

**风扇档位：** 1 – 6

#### 3.1.8 投影幕布 projector

```json
{"action": "set_projector", "params": {"up": true}}
{"action": "set_projector", "params": {"down": true}}
```

#### 3.1.9 场景模式 scene

```json
{"action": "activate_scene", "params": {"scene": "night_mode"}}
{"action": "activate_scene", "params": {"scene": "all_on"}}
{"action": "activate_scene", "params": {"scene": "all_off"}}
{"action": "activate_scene", "params": {"scene": "work_mode"}}
{"action": "activate_scene", "params": {"scene": "relax_mode"}}
```

#### 3.1.10 房间模式 room_mode

```json
{"action": "set_room_mode", "params": {"mode": "do_not_disturb", "state": "on"}}
{"action": "set_room_mode", "params": {"mode": "do_not_disturb", "state": "off"}}
{"action": "set_room_mode", "params": {"mode": "cleaning", "state": "on"}}
{"action": "set_room_mode", "params": {"mode": "cleaning", "state": "off"}}
```

---

### 3.2 服务请求（service-request）

#### 3.2.1 呼叫服务

```json
{"action": "call_service", "params": {"type": "front_desk"}}
{"action": "call_service", "params": {"type": "housekeeping"}}
{"action": "call_service", "params": {"type": "concierge"}}
{"action": "call_service", "params": {"type": "maintenance"}}
{"action": "call_service", "params": {"type": "manager"}}
{"action": "call_service", "params": {"type": "laundry"}}
```

| type | 服务 |
|---|---|
| `front_desk` | 前台 |
| `housekeeping` | 客房服务 |
| `concierge` | 礼宾 |
| `maintenance` | 维修 |
| `manager` | 大堂经理 |
| `laundry` | 洗衣服务 |

#### 3.2.2 物品配送

```json
{"action": "add_delivery", "params": {"item": "water", "quantity": 2}}
{"action": "add_delivery", "params": {"item": "towel", "quantity": 1}}
{"action": "add_delivery", "params": {"item": "toiletries", "quantity": 1}}
{"action": "add_delivery", "params": {"item": "toothbrush", "quantity": 1}}
{"action": "add_delivery", "params": {"item": "toothpaste", "quantity": 1}}
{"action": "add_delivery", "params": {"item": "slippers", "quantity": 1}}
```

#### 3.2.3 闹钟

```json
{"action": "set_alarm", "params": {"time": "07:00", "date": "2026-05-23"}}
{"action": "cancel_alarm", "params": {}}
{"action": "query_alarm", "params": {}}
```

**限制：** 闹钟仅可在当前时间起 24 小时内设置。

#### 3.2.4 报修

```json
{"action": "report_repair", "params": {"type": "ac"}}
{"action": "report_repair", "params": {"type": "network"}}
{"action": "report_repair", "params": {"type": "toilet"}}
{"action": "report_repair", "params": {"type": "lighting"}}
```

| type | 说明 |
|---|---|
| `network` | 网络问题 |
| `bathroom` | 浴室问题 |
| `tv` | 电视问题 |
| `toilet` | 马桶问题 |
| `phone` | 电话问题 |
| `heating_pad` | 加热垫问题 |
| `faucet` | 水龙头问题 |
| `desk` | 桌子问题 |
| `bathtub` | 浴缸开关问题 |
| `ac` | 空调问题 |
| `lighting` | 灯具问题 |
| `other` | 其他问题 |

---

### 3.3 信息查询（info-query）

信息查询 Skill 不产出 `commands`，仅产出 `reply` 文本供 TTS 播报。

```json
{
  "type": "response",
  "reply": "Lap Pool在二楼，开放时间早上7点至晚上9点，是长型运动泳池",
  "commands": []
}
```

---

### 3.4 客房点餐（room-ordering）

#### 3.4.1 快捷菜单下单

```json
{"action": "add_to_cart", "params": {"item": "hainanese_chicken_rice", "quantity": 1}}
{"action": "add_to_cart", "params": {"item": "caesar_salad", "quantity": 2}}
```

#### 3.4.2 饮料下单

```json
{"action": "add_to_cart", "params": {"item": "cappuccino", "quantity": 1}}
{"action": "add_to_cart", "params": {"item": "fresh_orange_juice", "quantity": 2}}
```

#### 3.4.3 购物车管理

```json
{"action": "view_cart", "params": {}}
{"action": "remove_from_cart", "params": {"item": "caesar_salad"}}
{"action": "modify_quantity", "params": {"item": "hainanese_chicken_rice", "quantity": 3}}
{"action": "add_note", "params": {"note": "少盐"}}
{"action": "add_note", "params": {"note": "extra spicy"}}
```

#### 3.4.4 确认/取消

```json
{"action": "confirm_order", "params": {}}
{"action": "cancel_order", "params": {}}
```

#### 3.4.5 早餐套餐配置

```json
{"action": "configure_meal_set", "params": {"set_type": "continental", "choices": {"cereal": "Muesli", "milk": "Fresh Milk", "juice": "Orange Juice", "drink": "Coffee"}}}
{"action": "configure_meal_set", "params": {"set_type": "local", "choices": {"porridge": "Chicken Porridge", "juice": "Orange Juice", "drink": "Tea"}}}
{"action": "configure_meal_set", "params": {"set_type": "vitality", "choices": {"juice": "Watermelon Juice", "drink": "Coffee"}}}
```

| set_type | 名称 | 价格 |
|---|---|---|
| `continental` | 欧式早餐 | SGD 28 |
| `local` | 本地早餐 | SGD 28 |
| `vitality` | 活力早餐 | SGD 34 |

---

### 3.5 闲聊（chitchat）

闲聊 Skill 不产出 `commands`。仅 `reply` 文本。

```json
{
  "type": "response",
  "reply": "您好！有什么可以帮您的吗？",
  "commands": []
}
```

---

## 4. 住客自然语言示例

以下示例展示住客的各种表达方式，系统均能正确理解。

### 4.1 设备控制

| 住客说 | 系统理解 | 输出 command |
|---|---|---|
| "开灯" | 没说位置→全屋开灯 | `set_light {on: true}` |
| "把卧室的灯调暗一点" | 精确位置+动作 | `set_light {brightness: 40}` |
| "好热啊" | 感受即指令→调低温度 | `set_ac {temperature: 22}` |
| "太冷了" | 感受即指令→调高温度 | `set_ac {temperature: 26}` |
| "关灯然后打开窗帘" | 复合指令拆分 | `set_light {on: false}` + `set_curtain {open: 100}` |
| "晚安" | 关键词→夜间场景 | `activate_scene {scene: night_mode}` |
| "空调好吵，有噪音" | 故障→报修 | `report_repair {type: ac}` |
| "开灯开" | 尾音冗余→忽略 | `set_light {on: true}` |
| "把把灯打开" | 口吃→合并 | `set_light {on: true}` |

### 4.2 服务请求

| 住客说 | 输出 |
|---|---|
| "叫前台" | `call_service {type: front_desk}` |
| "送两瓶水" | `add_delivery {item: water, quantity: 2}` |
| "明天早上7点叫我" | `set_alarm {time: 07:00, date: tomorrow}` |
| "网络连不上" | `report_repair {type: network}` |

### 4.3 信息查询

| 住客说 | 系统回复 |
|---|---|
| "泳池在几楼" | Lap Pool 位于二楼... |
| "健身房几点关门" | Anytime Fitness 全天候开放 |
| "附近有什么好吃的" | 推荐 Apartment Coffee... |
| "推荐一个景点" | 推荐新加坡植物园... |

### 4.4 客房点餐

| 住客说 | 流程 |
|---|---|
| "来一份海南鸡饭" | 直接加购→确认 |
| "来一份5号餐" | 编号匹配→经典凯撒沙拉→确认 |
| "来一份欧式早餐" | 逐项引导：谷物碗→牛奶→果汁→饮品→确认 |
| "我要两份本地早餐" | 逐份配置，第二份可选相同/不同 |
| "我点了什么" | 列出购物车 |
| "少盐" / "不要香菜" | 为最近菜品加备注 |
| "确认" | 提交订单 |
| "不要了" | 清空购物车 |

---

## 5. 对接指南

### 5.1 客房面板对接

面板负责：拾音 → ASR → 本系统 → TTS 播报 + 面板 UI 更新

```
[麦克风] → [ASR引擎] → text → WebSocket send
                                         ↓
                                   本系统处理
                                         ↓
[扬声器] ← TTS(reply) ←────── { reply, commands } ← WebSocket recv
[面板UI] ← 解析 commands 更新界面状态
```

**Python 示例：**

```python
import asyncio
import websockets
import json

async def panel_handler(room_id: str):
    uri = "ws://localhost:8765"
    async with websockets.connect(uri) as ws:
        # 发送首条消息，指定房间
        await ws.send(json.dumps({
            "type": "message", "id": "1",
            "text": "开灯", "room_id": room_id,
        }, ensure_ascii=False))

        while True:
            resp = json.loads(await ws.recv())
            if resp["type"] == "response":
                # 播报 reply
                play_tts(resp["reply"])

                # 处理 commands
                for cmd in resp.get("commands", []):
                    handle_command(cmd["action"], cmd.get("params", {}))

            elif resp["type"] == "error":
                # 播报错误信息
                play_tts(resp["reply"])
```

### 5.2 IoT 网关对接

IoT 网关只需关注 `commands` 数组。按 `action` 字段路由到对应的设备协议（Zigbee/MQTT/Modbus 等）。

**处理逻辑：**

```python
def handle_command(action: str, params: dict):
    # 解析 action 格式：set_{device} 或 activate_{scene} 等
    if action.startswith("set_"):
        device = action[4:]  # "set_light" → "light"
        iot_write(device, params)
    elif action == "activate_scene":
        scene = params["scene"]
        apply_scene_preset(scene)
    elif action == "set_room_mode":
        update_room_status(params["mode"], params["state"])
```

### 5.3 PMS 对接

酒店 PMS 需处理 service-request 和 room-ordering 的 commands。

**服务类：**

```python
def handle_service_command(action: str, params: dict):
    if action == "call_service":
        pms_dispatch_staff(params["type"], room_id)
    elif action == "add_delivery":
        pms_create_delivery_task(params["item"], params["quantity"], room_id)
    elif action == "set_alarm":
        pms_set_wakeup_call(params["time"], params["date"], room_id)
    elif action == "report_repair":
        pms_create_maintenance_ticket(params["type"], room_id)
```

**点餐类：**

```python
def handle_order_command(action: str, params: dict):
    if action == "add_to_cart":
        pos_add_item(params["item"], params.get("quantity", 1))
    elif action == "confirm_order":
        order = pos_get_cart(room_id)
        pos_submit_order(room_id, order)
    elif action == "cancel_order":
        pos_clear_cart(room_id)
```

---

## 6. 多语言支持

系统自动检测住客使用的语言，并以相同语言回复。

| 语言 | 代码 | 说明 |
|---|---|---|
| 普通话 | `zh` | 中国大陆及华语住客 |
| 粤语 | `yue` | 香港、广东及海外粤语住客 |
| 英语 | `en` | 国际住客 |

住客无需手动切换语言。系统根据输入文本特征自动判断。

```
住客: "Turn on the lights"
系统: "Turning on the lights"           ← 英文回复

住客: "唔該幫我熄咗盞燈"
系统: "正在幫你熄燈"                    ← 粤语回复
```

---

## 7. Session 管理

系统以房间号为单位维护会话状态。同一房间的多次请求会共享上下文，支持：

- **省略指代回填：** 上一轮 "把卧室灯打开" → 下一轮 "再调暗一点" → 自动识别操作对象是"卧室灯"
- **点餐购物车持久化：** 24 小时内同一房间的购物车状态保持
- **闹钟持久化：** 退房前闹钟持续有效

**Session 生命周期：**
- 创建：首次收到该房间号的消息
- 更新：每次成功处理请求
- 过期：最后一次交互后 24 小时自动清理

---

## 8. 安全边界

系统在以下场景会拒绝执行并返回 `reason: "safety_blocked"`：

| 用户意图 | 拒绝原因 |
|---|---|
| "把整层楼的灯关了" | 超出房间范围 |
| "让灯不停闪烁" | 危险操作 |
| "播放周杰伦的歌" | 不支持的功能 |
| "连接蓝牙" | 不支持的功能 |
| "打开门锁" | 安全相关操作 |
| "查看监控" | 安全相关操作 |

---

## 9. 性能指标

| 指标 | 典型值 |
|---|---|
| 单次请求延迟（不含 LLM） | < 50ms |
| 单次请求延迟（含 LLM） | 500–2000ms |
| 最大并发连接数 | 取决于服务器资源 |
| Session TTL | 24 小时 |

---

## 10. 完整对话示例

```
Client → {"type":"message","id":"msg-1","text":"开灯","room_id":"1206"}
Server ← {"type":"response","id":"msg-1","reply":"正在为您开灯","lang":"zh","commands":[{"action":"set_light","params":{"on":true}}],"plan_id":"p-001","elapsed_ms":850}

Client → {"type":"message","id":"msg-2","text":"好热啊","room_id":"1206"}
Server ← {"type":"response","id":"msg-2","reply":"正在帮您调低空调温度","lang":"zh","commands":[{"action":"set_ac","params":{"temperature":22}}],"plan_id":"p-002","elapsed_ms":920}

Client → {"type":"message","id":"msg-3","text":"我想点餐","room_id":"1206"}
Server ← {"type":"response","id":"msg-3","reply":"正在为您打开菜单，您想吃什么？","lang":"zh","commands":[],"plan_id":"p-003","elapsed_ms":720}

Client → {"type":"message","id":"msg-4","text":"来一份海南鸡饭","room_id":"1206"}
Server ← {"type":"response","id":"msg-4","reply":"已添加海南鸡饭，确认下单吗？","lang":"zh","commands":[{"action":"add_to_cart","params":{"item":"hainanese_chicken_rice","quantity":1}}],"plan_id":"p-004","elapsed_ms":890}

Client → {"type":"message","id":"msg-5","text":"确认","room_id":"1206"}
Server ← {"type":"response","id":"msg-5","reply":"正在为您确认订单","lang":"zh","commands":[{"action":"confirm_order","params":{}}],"plan_id":"p-005","elapsed_ms":760}

Client → {"type":"message","id":"msg-6","text":"晚安","room_id":"1206"}
Server ← {"type":"response","id":"msg-6","reply":"晚安，祝您好梦","lang":"zh","commands":[{"action":"activate_scene","params":{"scene":"night_mode"}}],"plan_id":"p-006","elapsed_ms":780}
```

---

## 附录 A — 测试客户端（Node.js）

```javascript
// test-client.js
const WebSocket = require('ws');
const ws = new WebSocket('ws://localhost:8765');
const readline = require('readline');
const rl = readline.createInterface({ input: process.stdin, output: process.stdout });

let msgId = 0;

ws.on('open', () => {
  console.log('Connected. Type your message (or /quit):');
  rl.prompt();
  rl.on('line', (text) => {
    if (text === '/quit') { ws.close(); rl.close(); return; }
    ws.send(JSON.stringify({
      type: 'message', id: String(++msgId), text, room_id: '1206'
    }));
    rl.prompt();
  });
});

ws.on('message', (data) => {
  const resp = JSON.parse(data.toString());
  if (resp.type === 'response') {
    console.log(`\nAssistant: ${resp.reply}`);
    if (resp.commands.length > 0) {
      console.log('Commands:', JSON.stringify(resp.commands, null, 2));
    }
  } else {
    console.log(`\nError [${resp.reason}]: ${resp.reply}`);
  }
  rl.prompt();
});

ws.on('close', () => process.exit(0));
```

## 附录 B — 测试客户端（Python）

```python
# test-client.py
import asyncio
import websockets
import json

async def test():
    uri = "ws://localhost:8765"
    async with websockets.connect(uri) as ws:
        msg_id = 0
        while True:
            text = input("You: ")
            if text == "/quit":
                break
            msg_id += 1
            await ws.send(json.dumps({
                "type": "message", "id": str(msg_id),
                "text": text, "room_id": "1206",
            }, ensure_ascii=False))
            resp = json.loads(await ws.recv())
            if resp["type"] == "response":
                print(f"Assistant: {resp['reply']}")
                if resp.get("commands"):
                    print(f"Commands: {json.dumps(resp['commands'], indent=2, ensure_ascii=False)}")
            else:
                print(f"Error [{resp.get('reason')}]: {resp['reply']}")

asyncio.run(test())
```
