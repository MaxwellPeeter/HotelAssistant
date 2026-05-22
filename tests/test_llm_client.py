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
