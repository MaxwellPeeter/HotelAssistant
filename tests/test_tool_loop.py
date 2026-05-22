import json

import pytest

from src.llm.client import LLMClient
from src.llm.types import LLMMessage, LLMTool, LLMResponse
from src.llm.tool_loop import run_tool_loop, _extract_tool_calls


class LoopStubAdapter:
    """Simulates: 1st call = tool_use, 2nd call = final text"""

    def __init__(self):
        self.call = 0

    async def complete(self, messages, tools=None, **kwargs):
        self.call += 1
        if self.call == 1:
            # Return tool_use response
            return LLMResponse(
                content=json.dumps({
                    "text": "",
                    "tool_calls": [{"id": "tc_1", "name": "test_tool", "input": {"key": "value"}}],
                }, ensure_ascii=False),
                model="stub",
            )
        else:
            # Return final text response
            return LLMResponse(
                content=json.dumps({"reply_text": "已完成", "commands": [{"action": "test", "params": {}}]}, ensure_ascii=False),
                model="stub",
            )


def test_extract_tool_calls():
    resp = LLMResponse(content=json.dumps({"text": "", "tool_calls": [{"id": "tc_1", "name": "t1", "input": {}}]}), model="s")
    calls = _extract_tool_calls(resp)
    assert len(calls) == 1
    assert calls[0]["name"] == "t1"


def test_extract_tool_calls_no_calls():
    resp = LLMResponse(content=json.dumps({"reply_text": "done", "commands": []}), model="s")
    calls = _extract_tool_calls(resp)
    assert calls == []


def test_extract_tool_calls_plain_text():
    resp = LLMResponse(content="plain text response", model="s")
    calls = _extract_tool_calls(resp)
    assert calls == []


@pytest.mark.asyncio
async def test_tool_loop_executes_and_returns():
    adapter = LoopStubAdapter()
    client = LLMClient(adapter=adapter)
    messages = [LLMMessage(role="user", content="test")]
    tools = [LLMTool(name="test_tool", description="A test tool", parameters={})]

    executed = []

    async def handler(params):
        executed.append(params)
        return {"success": True}

    result = await run_tool_loop(client, messages, tools, {"test_tool": handler})
    assert len(executed) == 1
    assert executed[0] == {"key": "value"}
    assert "完成" in result


@pytest.mark.asyncio
async def test_tool_loop_max_iterations():
    """When LLM keeps returning tool_use, stop at max"""

    class InfiniteStub:
        async def complete(self, messages, tools=None, **kwargs):
            return LLMResponse(
                content=json.dumps({"text": "", "tool_calls": [{"id": "tc_1", "name": "t", "input": {}}]}),
                model="stub",
            )

    client = LLMClient(adapter=InfiniteStub())
    messages = [LLMMessage(role="user", content="test")]
    tools = [LLMTool(name="t", description="t", parameters={})]

    async def handler(params):
        return {"ok": True}

    result = await run_tool_loop(client, messages, tools, {"t": handler}, max_iterations=3)
    # Should return something, not hang
    assert isinstance(result, str)


@pytest.mark.asyncio
async def test_tool_loop_unknown_tool():
    """When tool name has no handler, report error back to LLM"""

    class UnknownToolStub:
        call = 0

        async def complete(self, messages, tools=None, **kwargs):
            self.call += 1
            if self.call == 1:
                return LLMResponse(
                    content=json.dumps({"text": "", "tool_calls": [{"id": "tc_1", "name": "nonexistent_tool", "input": {}}]}),
                    model="stub",
                )
            else:
                return LLMResponse(
                    content=json.dumps({"reply_text": "handled unknown tool"}),
                    model="stub",
                )

    client = LLMClient(adapter=UnknownToolStub())
    messages = [LLMMessage(role="user", content="test")]
    result = await run_tool_loop(client, messages, [], {}, max_iterations=3)
    assert "handled unknown tool" in result


@pytest.mark.asyncio
async def test_tool_loop_no_tools_no_calls():
    """When no tool_use, return immediately"""

    class NoToolStub:
        async def complete(self, messages, tools=None, **kwargs):
            return LLMResponse(content=json.dumps({"reply_text": "hello"}), model="stub")

    client = LLMClient(adapter=NoToolStub())
    messages = [LLMMessage(role="user", content="test")]
    result = await run_tool_loop(client, messages, [], {}, max_iterations=5)
    assert "hello" in result
