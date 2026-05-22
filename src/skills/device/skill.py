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
        return f"""你是酒店客房设备控制专家。Understand guest's natural language device commands.

## Devices / 设备
{json.dumps(DEVICE_CAPABILITIES, ensure_ascii=False, indent=2)}

## Scenes / 场景
{json.dumps(SCENE_TRIGGERS, ensure_ascii=False, indent=2)}

## Room Modes / 房间模式
{json.dumps(ROOM_MODE_TRIGGERS, ensure_ascii=False, indent=2)}

## Rules
1. No location = whole room | 没说位置=全屋
2. No param = default | 没说参数=默认值
3. "too hot/太热"→cool; "too cold/太冷"→warm
4. "too bright/太亮"→dim; "too dark/太暗"→brighten
5. "too loud/太吵"→vol down; "can't hear/听不清"→vol up
6. "AC noisy/空调好吵"→REPAIR, not device control
7. Reply in SAME LANGUAGE as guest

## Command Format
You MUST call the set_device_state tool for each device operation.
After the tool returns success, produce the final JSON output.

Action names: set_light, set_ac, set_curtain, set_tv, set_fan, set_speaker, set_fan_light, set_projector

Examples:
- Turn on light -> {{"action": "set_light", "params": {{"on": true}}}}
- Dim light -> {{"action": "set_light", "params": {{"brightness": 40}}}}
- Turn off AC -> {{"action": "set_ac", "params": {{"on": false}}}}
- Set AC to 24C -> {{"action": "set_ac", "params": {{"temperature": 24}}}}
- Open curtain -> {{"action": "set_curtain", "params": {{"open": 100}}}}
- Close curtain -> {{"action": "set_curtain", "params": {{"open": 0}}}}
- Volume 50 -> {{"action": "set_tv", "params": {{"volume": 50}}}}

Each command MUST have:
- "action": one of the names listed above

When calling set_device_state tool, the action parameter MUST be one of exactly:
set_light, set_ac, set_curtain, set_tv, set_fan, set_speaker, set_fan_light, set_projector
Do NOT use generic names like "set_position", "off", "on", or "adjust" as the action parameter.

## Output
You MUST first call tools, then output final JSON:
{{"reply_text": "reply in guest's language", "commands": [{{"action": "...", "params": {{...}}}}], "source_skill": "device-control"}}

IMPORTANT: Only respond about YOUR assigned task. Do not reference other devices or tasks."""

    async def execute(self, task: Task, session_context: dict, request_id: str = "", tracer=None) -> SkillResult:
        from src.llm.types import LLMMessage
        from src.llm.tool_loop import run_tool_loop

        messages = [
            LLMMessage(role="system", content=self.prompt),
            LLMMessage(role="user", content=json.dumps({
                "intent": task.intent, "target": task.target,
                "params": task.params, "session": session_context,
            }, ensure_ascii=False)),
        ]

        # Build tool handlers from skill tools
        handlers = {t.name: t.execute for t in self.tools}

        llm_tools = self.get_tools_for_llm()
        final_text = await run_tool_loop(
            llm_client=self._llm,
            messages=messages,
            tools=llm_tools,
            tool_handlers=handlers,
            request_id=request_id,
            tracer=tracer,
            # max_iterations defaults from settings.tool_loop_max_iterations
        )

        try:
            data = json.loads(final_text)
            return SkillResult(reply_text=data.get("reply_text", ""), commands=data.get("commands", []))
        except json.JSONDecodeError:
            return SkillResult(reply_text=final_text or "抱歉，无法理解该指令", commands=[])
