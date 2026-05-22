import json
import pytest
from src.skills.service.skill import ServiceSkill
from src.skills.base import Task
from src.llm.client import LLMClient
from src.llm.types import LLMResponse


class ServiceStubAdapter:
    async def complete(self, messages, tools=None, **kwargs):
        resp = {
            "reply_text": "已呼叫前台",
            "commands": [{"action": "call_service", "params": {"type": "front_desk"}}],
        }
        return LLMResponse(content=json.dumps(resp, ensure_ascii=False), model="stub")


@pytest.fixture
def skill():
    return ServiceSkill(llm_client=LLMClient(adapter=ServiceStubAdapter()))


def test_name(skill):
    assert skill.name == "service-request"


def test_tools(skill):
    names = [t.name for t in skill.tools]
    for n in ["call_service", "add_delivery_item", "set_alarm", "report_repair"]:
        assert n in names


def test_hooks(skill):
    assert len(skill.pre_hooks) == 1
    assert len(skill.post_hooks) == 1


@pytest.mark.asyncio
async def test_call_front_desk(skill):
    task = Task(skill="service-request", intent="call_service", target="front_desk")
    result = await skill.execute(task, {"room_id": "1206"})
    assert "前台" in result.reply_text


@pytest.mark.asyncio
async def test_set_alarm(skill):
    task = Task(skill="service-request", intent="set_alarm", target="alarm", params={"time": "07:00", "date": "tomorrow"})
    result = await skill.execute(task, {"room_id": "1206"})
    assert result.reply_text is not None


@pytest.mark.asyncio
async def test_report_repair(skill):
    task = Task(skill="service-request", intent="report_repair", target="ac")
    result = await skill.execute(task, {"room_id": "1206"})
    assert result.reply_text is not None


def test_pre_hook_passes():
    from src.skills.service.hooks_pre import check_service_safety
    task = Task(skill="service-request", intent="call_service", target="front_desk")
    result = check_service_safety(task)
    assert result.exit_code == 0


def test_post_hook_rejects_empty_reply():
    from src.skills.service.hooks_post import validate_output_schema
    from src.skills.base import SkillResult
    output = SkillResult(reply_text="", commands=[])
    task = Task(skill="service-request", intent="call_service", target="front_desk")
    result = validate_output_schema(output, task)
    assert result.exit_code == 2


def test_post_hook_rejects_non_list_commands():
    from src.skills.service.hooks_post import validate_output_schema
    from src.skills.base import SkillResult
    output = SkillResult(reply_text="hello", commands="not_a_list")
    task = Task(skill="service-request", intent="call_service", target="front_desk")
    result = validate_output_schema(output, task)
    assert result.exit_code == 2


def test_post_hook_accepts_valid_output():
    from src.skills.service.hooks_post import validate_output_schema
    from src.skills.base import SkillResult
    output = SkillResult(reply_text="已呼叫前台", commands=[{"action": "call_service"}])
    task = Task(skill="service-request", intent="call_service", target="front_desk")
    result = validate_output_schema(output, task)
    assert result.exit_code == 0
