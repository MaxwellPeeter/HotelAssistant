import json
from src.skills.base import Skill, Task, SkillResult
from src.skills.device.tools import (
    SetDeviceStateTool, GetDeviceStateTool, ActivateSceneTool, SetRoomModeTool
)
from src.skills.device.hooks_pre import validate_device_params, check_safety_bounds
from src.skills.device.hooks_post import validate_output_schema
from src.skills.device.knowledge import DEVICE_CAPABILITIES, SCENE_TRIGGERS, ROOM_MODE_TRIGGERS


class DeviceSkill(Skill):
    name = "device-control"
    description = (
        "Control room devices including lights, AC, curtains, TV, fan, "
        "speaker, fan-light, projector screen, and scene modes. Use when "
        "guest wants to adjust room environment."
    )
    allowed_tools = ["set_device_state", "get_device_state", "activate_scene", "set_room_mode"]

    def __init__(self, llm_client):
        super().__init__()
        self._llm = llm_client
        self.pre_hooks = [validate_device_params, check_safety_bounds]
        self.post_hooks = [validate_output_schema]
        self.tools = [
            SetDeviceStateTool(), GetDeviceStateTool(),
            ActivateSceneTool(), SetRoomModeTool(),
        ]
        self.prompt = self._build_prompt()

    def _build_prompt(self):
        return f"""你是酒店客房设备控制专家。理解住客的自然语言设备操作意图，生成控制指令和语音反馈。

## 可控设备
{json.dumps(DEVICE_CAPABILITIES, ensure_ascii=False, indent=2)}

## 场景模式
{json.dumps(SCENE_TRIGGERS, ensure_ascii=False, indent=2)}

## 房间模式
{json.dumps(ROOM_MODE_TRIGGERS, ensure_ascii=False, indent=2)}

## 规则
1. 没说位置→全屋。没说参数→默认值
2. "太热/im hot"→调低温度；"太冷/freezing"→调高温度
3. "太亮/too bright"→调暗；"太暗"→调亮
4. "太吵/too loud"→降音量；"听不清"→升音量
5. "空调好吵/漏水/坏了"→报修，不是设备调节

## 输出格式
返回 JSON: {{"reply_text": "语音反馈文案", "commands": [{{"action": "...", "params": {{...}}}}]}}"""

    async def execute(self, task: Task, session_context: dict) -> SkillResult:
        from src.llm.types import LLMMessage
        messages = [
            LLMMessage(role="system", content=self.prompt),
            LLMMessage(role="user", content=json.dumps({
                "intent": task.intent, "target": task.target,
                "params": task.params, "session": session_context,
            }, ensure_ascii=False)),
        ]
        response = await self._llm.complete(messages, tools=self.get_tools_for_llm())
        try:
            data = json.loads(response.content)
            return SkillResult(reply_text=data.get("reply_text", ""), commands=data.get("commands", []))
        except json.JSONDecodeError:
            return SkillResult(reply_text="抱歉，无法理解该指令", commands=[])
