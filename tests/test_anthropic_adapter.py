import pytest
from src.llm.adapters.anthropic import AnthropicAdapter
from src.llm.types import LLMMessage, LLMTool


def test_adapter_constructs_correct_headers():
    adapter = AnthropicAdapter(model="claude-sonnet-4-6", api_key="test-key")
    headers = adapter._build_headers()
    assert headers["x-api-key"] == "test-key"
    assert headers["anthropic-version"] == "2023-06-01"
    assert headers["content-type"] == "application/json"


def test_adapter_formats_messages():
    adapter = AnthropicAdapter(model="claude-sonnet-4-6", api_key="key")
    messages = [
        LLMMessage(role="system", content="You are helpful"),
        LLMMessage(role="user", content="Hello"),
    ]
    body = adapter._build_request_body(messages, max_tokens=1024)
    assert body["model"] == "claude-sonnet-4-6"
    assert body["max_tokens"] == 1024
    assert body["system"] == "You are helpful"
    assert len(body["messages"]) == 1
    assert body["messages"][0]["role"] == "user"


def test_adapter_formats_tools():
    adapter = AnthropicAdapter(model="claude-sonnet-4-6", api_key="key")
    tools = [LLMTool(name="test_tool", description="A test", parameters={"type": "object"})]
    body = adapter._build_request_body([LLMMessage(role="user", content="test")], tools=tools)
    assert "tools" in body
    assert body["tools"][0]["name"] == "test_tool"
