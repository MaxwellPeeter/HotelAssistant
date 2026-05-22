import json, pytest
from src.skills.chitchat.skill import ChitchatSkill
from src.skills.base import Task
from src.llm.client import LLMClient
from src.llm.types import LLMResponse


class ChitchatStub:
    async def complete(self, messages, tools=None, **kwargs):
        return LLMResponse(content=json.dumps({"reply_text": "您好！有什么可以帮您的吗？", "commands": []}, ensure_ascii=False), model="stub")


@pytest.fixture
def skill():
    return ChitchatSkill(llm_client=LLMClient(adapter=ChitchatStub()))


def test_name(skill): assert skill.name == "chitchat"
def test_no_tools(skill): assert len(skill.tools) == 0
def test_no_hooks(skill): assert len(skill.pre_hooks) == 0 and len(skill.post_hooks) == 0

@pytest.mark.asyncio
async def test_greeting(skill):
    task = Task(skill="chitchat", intent="greet", target="你好")
    result = await skill.execute(task, {})
    assert len(result.reply_text) > 0
    assert result.commands == []
