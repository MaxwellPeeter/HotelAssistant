import json
import pytest
from src.skills.device.skill import DeviceSkill
from src.skills.base import Task
from src.llm.client import LLMClient
from src.llm.types import LLMResponse


class DeviceStubAdapter:
    async def complete(self, messages, tools=None, **kwargs):
        return LLMResponse(
            content=json.dumps({
                "reply_text": "正在为您开灯",
                "commands": [{"action": "set_light", "params": {"on": True}}],
            }, ensure_ascii=False),
            model="stub",
        )


@pytest.fixture
def device_skill():
    return DeviceSkill(llm_client=LLMClient(adapter=DeviceStubAdapter()))


def test_device_skill_name():
    skill = DeviceSkill(llm_client=LLMClient(adapter=DeviceStubAdapter()))
    assert skill.name == "device-control"


def test_device_skill_tools(device_skill):
    tool_names = [t.name for t in device_skill.tools]
    assert "set_device_state" in tool_names
    assert "activate_scene" in tool_names


def test_device_skill_has_hooks(device_skill):
    assert len(device_skill.pre_hooks) == 2
    assert len(device_skill.post_hooks) == 1


@pytest.mark.asyncio
async def test_device_skill_execute_turn_on_light(device_skill):
    task = Task(skill="device-control", intent="turn_on", target="light")
    result = await device_skill.execute(task, {"room_id": "1206"})
    assert "灯" in result.reply_text
    assert len(result.commands) == 1


def test_pre_hook_rejects_out_of_range_temp():
    from src.skills.device.hooks_pre import validate_device_params
    task = Task(skill="device", intent="set_temp", target="ac", params={"temperature": 50})
    result = validate_device_params(task)
    assert result.exit_code == 2


def test_post_hook_rejects_empty_reply():
    from src.skills.device.hooks_post import validate_output_schema
    from src.skills.base import SkillResult
    output = SkillResult(reply_text="", commands=[])
    task = Task(skill="device", intent="turn_on", target="light")
    result = validate_output_schema(output, task)
    assert result.exit_code == 2


def test_post_hook_accepts_valid_output():
    from src.skills.device.hooks_post import validate_output_schema
    from src.skills.base import SkillResult
    output = SkillResult(reply_text="已开灯", commands=[{"action": "set_light"}])
    task = Task(skill="device", intent="turn_on", target="light")
    result = validate_output_schema(output, task)
    assert result.exit_code == 0
