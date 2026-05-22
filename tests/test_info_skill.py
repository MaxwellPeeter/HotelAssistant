import json
import pytest
from src.skills.info.skill import InfoSkill
from src.skills.base import Task
from src.llm.client import LLMClient
from src.llm.types import LLMResponse


class InfoStub:
    async def complete(self, messages, tools=None, **kwargs):
        return LLMResponse(
            content=json.dumps(
                {"reply_text": "Lap Pool在二楼，开放时间7:00-21:00", "commands": []},
                ensure_ascii=False,
            ),
            model="stub",
        )


@pytest.fixture
def skill():
    return InfoSkill(llm_client=LLMClient(adapter=InfoStub()))


def test_name(skill):
    assert skill.name == "info-query"


def test_no_pre_hooks(skill):
    assert len(skill.pre_hooks) == 0


def test_tools(skill):
    assert any(t.name == "query_facility" for t in skill.tools)
    assert any(t.name == "query_weather" for t in skill.tools)


@pytest.mark.asyncio
async def test_query_pool(skill):
    task = Task(skill="info-query", intent="query", target="pool")
    result = await skill.execute(task, {})
    assert "Pool" in result.reply_text or "泳池" in result.reply_text
    assert result.commands == []
