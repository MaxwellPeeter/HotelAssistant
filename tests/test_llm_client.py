from src.llm.types import LLMMessage, LLMResponse, LLMUsage


def test_llm_message_creation():
    msg = LLMMessage(role="user", content="开灯")
    assert msg.role == "user"
    assert msg.content == "开灯"


def test_llm_response_with_usage():
    resp = LLMResponse(
        content='{"plan": "test"}',
        usage=LLMUsage(prompt_tokens=100, completion_tokens=50),
        model="test-model",
        finish_reason="stop",
    )
    assert resp.usage.total_tokens == 150
    assert resp.model == "test-model"


def test_llm_tool_creation():
    from src.llm.types import LLMTool
    tool = LLMTool(name="test_tool", description="A test tool", parameters={"type": "object"})
    assert tool.name == "test_tool"
    assert tool.description == "A test tool"


def test_llm_tool_call_creation():
    from src.llm.types import LLMToolCall
    call = LLMToolCall(id="call_1", name="set_light", arguments={"on": True})
    assert call.id == "call_1"
    assert call.arguments["on"] is True


import pytest
from src.llm.client import LLMClient
from src.llm.types import LLMMessage, LLMTool


class FakeAdapter:
    """Fake LLM adapter for testing."""
    def __init__(self, model: str, api_key: str, base_url: str = ""):
        self.model = model
        self.api_key = api_key
        self.base_url = base_url
        self.last_messages = []
        self.last_tools = []

    async def complete(self, messages: list, tools: list | None = None, **kwargs):
        self.last_messages = messages
        self.last_tools = tools or []
        from src.llm.types import LLMResponse
        return LLMResponse(
            content='{"test": true}',
            model=self.model,
        )


@pytest.mark.asyncio
async def test_llm_client_uses_adapter():
    adapter = FakeAdapter(model="test", api_key="key")
    client = LLMClient(adapter=adapter)
    messages = [LLMMessage(role="user", content="hello")]
    result = await client.complete(messages)
    assert result.model == "test"
    assert adapter.last_messages == messages


@pytest.mark.asyncio
async def test_llm_client_passes_tools():
    adapter = FakeAdapter(model="test", api_key="key")
    client = LLMClient(adapter=adapter)
    tools = [LLMTool(name="test_tool", description="A test tool", parameters={})]
    result = await client.complete([LLMMessage(role="user", content="test")], tools=tools)
    assert len(adapter.last_tools) == 1
    assert adapter.last_tools[0].name == "test_tool"
