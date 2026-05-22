import json
import pytest
from src.orchestrator.coordinator import Coordinator
from src.llm.client import LLMClient
from src.skills.registry import SkillRegistry
from src.llm.types import LLMMessage, LLMResponse


class StubAdapter:
    async def complete(self, messages, tools=None, **kwargs):
        plan = {
            "plan_id": "p-test-001",
            "lang": "zh",
            "tasks": [
                {"skill": "device", "intent": "turn_off", "target": "light", "params": {}},
            ],
            "context_refs": {"room_scope": "current_room"},
        }
        return LLMResponse(content=json.dumps(plan, ensure_ascii=False), model="stub")


@pytest.fixture
def coordinator():
    registry = SkillRegistry()
    from src.skills.base import Skill
    class FakeSkill(Skill):
        name = "device"
        description = "Control room devices"
    registry.register(FakeSkill())
    client = LLMClient(adapter=StubAdapter())
    return Coordinator(llm_client=client, skill_registry=registry)


def test_coordinator_normalize_strips_fillers():
    c = Coordinator.__new__(Coordinator)
    assert c._normalize("嗯...那个...开灯") == "开灯"
    assert c._normalize("把把灯打开") == "把灯打开"


def test_coordinator_normalize_strips_self_correction():
    c = Coordinator.__new__(Coordinator)
    result = c._normalize("开空调...不对，关灯")
    assert "关灯" in result


def test_coordinator_splits_compound():
    c = Coordinator.__new__(Coordinator)
    segments = c._split_compound("关灯然后打开窗帘")
    assert len(segments) == 2


def test_coordinator_splits_single():
    c = Coordinator.__new__(Coordinator)
    segments = c._split_compound("开灯")
    assert len(segments) == 1


def test_coordinator_safety_precheck_rejects():
    c = Coordinator.__new__(Coordinator)
    result = c._safety_precheck("帮我把门锁打开")
    assert result.exit_code == 2


@pytest.mark.asyncio
async def test_coordinator_generates_plan(coordinator):
    plan = await coordinator.plan("关灯", {"room_id": "1206", "lang": "zh"})
    assert plan["plan_id"] == "p-test-001"
    assert len(plan["tasks"]) == 1
    assert plan["tasks"][0]["skill"] == "device"


@pytest.mark.asyncio
async def test_coordinator_handles_empty_input(coordinator):
    plan = await coordinator.plan("嗯", {"room_id": "1206", "lang": "zh"})
    assert plan.get("error") or len(plan.get("tasks", [])) == 0


def test_coordinator_normalize_strips_yue_fillers():
    c = Coordinator.__new__(Coordinator)
    result = c._normalize("唔該幫我開燈啦")
    assert "唔該" not in result
    assert "啦" not in result


def test_coordinator_normalize_strips_en_fillers():
    c = Coordinator.__new__(Coordinator)
    result = c._normalize("um, well, can you turn on the lights?")
    assert result == "can you turn on the lights?"
