import json
import pytest
from src.llm.adapters.deepseek import DeepSeekAdapter
from src.llm.types import LLMMessage, LLMTool


def test_deepseek_headers():
    adapter = DeepSeekAdapter(model="deepseek-v4-pro", api_key="test-key")
    headers = adapter._build_headers()
    assert headers["Authorization"] == "Bearer test-key"
    assert headers["Content-Type"] == "application/json"


def test_deepseek_formats_messages():
    adapter = DeepSeekAdapter(model="deepseek-v4-pro", api_key="key")
    messages = [
        LLMMessage(role="system", content="You are helpful"),
        LLMMessage(role="user", content="你好"),
    ]
    body = adapter._build_request_body(messages, max_tokens=2048)
    assert body["model"] == "deepseek-v4-pro"
    assert body["max_tokens"] == 2048
    assert len(body["messages"]) == 2
    assert body["messages"][0]["role"] == "system"
    assert body["messages"][1]["role"] == "user"


def test_deepseek_formats_tools():
    adapter = DeepSeekAdapter(model="deepseek-v4-pro", api_key="key")
    tools = [LLMTool(name="test_tool", description="A test", parameters={"type": "object"})]
    body = adapter._build_request_body([LLMMessage(role="user", content="test")], tools=tools)
    assert "tools" in body
    assert body["tools"][0]["type"] == "function"
    assert body["tools"][0]["function"]["name"] == "test_tool"


def test_deepseek_default_model():
    adapter = DeepSeekAdapter(api_key="key")
    assert adapter.model == "deepseek-v4-pro"


def test_deepseek_base_url():
    adapter = DeepSeekAdapter(api_key="key")
    assert adapter.base_url == "https://api.deepseek.com"
