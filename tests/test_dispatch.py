import pytest
from src.orchestrator.dispatch import Dispatcher
from src.skills.registry import SkillRegistry
from src.safety.validator import SafetyValidator
from src.safety.rules import SAFETY_DENY_LIST, DEVICE_PARAM_BOUNDS
from src.skills.base import Skill, Task, SkillResult, TaskResult


class StubDeviceSkill(Skill):
    name = "device"
    description = "Control devices"
    allowed_tools = ["set_device_state"]

    async def execute(self, task, session, **kwargs):
        return SkillResult(reply_text="已关灯", commands=[{"action": "set_light", "params": {"on": False}}])


class FailingSkill(Skill):
    name = "failing"
    description = "Always fails"

    async def execute(self, task, session, **kwargs):
        raise RuntimeError("skill error")


@pytest.fixture
def dispatcher():
    registry = SkillRegistry()
    registry.register(StubDeviceSkill())
    registry.register(FailingSkill())
    safety = SafetyValidator(SAFETY_DENY_LIST, DEVICE_PARAM_BOUNDS)
    return Dispatcher(skill_registry=registry, safety_validator=safety, max_retries=2)


@pytest.mark.asyncio
async def test_dispatch_single_task(dispatcher):
    tasks = [Task(skill="device", intent="turn_off", target="light")]
    results = await dispatcher.dispatch(tasks, session={"room_id": "1206"})
    assert len(results) == 1
    assert results[0].status == "success"
    assert "关灯" in results[0].output["reply_text"]


@pytest.mark.asyncio
async def test_dispatch_missing_skill(dispatcher):
    tasks = [Task(skill="nonexistent", intent="test")]
    results = await dispatcher.dispatch(tasks, session={})
    assert results[0].status == "blocked"


@pytest.mark.asyncio
async def test_dispatch_parallel_tasks(dispatcher):
    tasks = [
        Task(skill="device", intent="turn_off", target="light"),
        Task(skill="device", intent="turn_off", target="curtain"),
    ]
    results = await dispatcher.dispatch(tasks, session={"room_id": "1206"})
    assert len(results) == 2
    assert all(r.status == "success" for r in results)


@pytest.mark.asyncio
async def test_dispatch_handles_exception(dispatcher):
    tasks = [Task(skill="failing", intent="test")]
    results = await dispatcher.dispatch(tasks, session={})
    assert results[0].status == "failed"
