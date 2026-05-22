import json
import pytest
from src.skills.ordering.skill import OrderingSkill
from src.skills.base import Task
from src.llm.client import LLMClient
from src.llm.types import LLMResponse


class OrderingStub:
    async def complete(self, messages, tools=None, **kwargs):
        return LLMResponse(content=json.dumps({
            "reply_text": "已添加海南鸡饭，确认下单吗？",
            "commands": [{"action": "add_to_cart", "params": {"item": "hainanese_chicken_rice", "quantity": 1}}],
        }, ensure_ascii=False), model="stub")


@pytest.fixture
def skill():
    return OrderingSkill(llm_client=LLMClient(adapter=OrderingStub()))


def test_name(skill):
    assert skill.name == "room-ordering"


def test_tools(skill):
    names = [t.name for t in skill.tools]
    for n in ["add_to_cart", "view_cart", "confirm_order", "configure_meal_set"]:
        assert n in names


def test_hooks(skill):
    assert len(skill.pre_hooks) == 1
    assert len(skill.post_hooks) == 1


def test_has_9_tools(skill):
    assert len(skill.tools) == 9


@pytest.mark.asyncio
async def test_add_chicken_rice(skill):
    task = Task(skill="room-ordering", intent="add_to_cart", target="hainanese_chicken_rice")
    result = await skill.execute(task, {"room_id": "1206"})
    assert "鸡饭" in result.reply_text or "chicken" in result.reply_text.lower()
