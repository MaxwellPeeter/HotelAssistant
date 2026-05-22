from typing import Protocol

from src.llm.types import LLMMessage, LLMResponse, LLMTool


class LLMAdapter(Protocol):
    """模型适配器接口，所有 LLM provider 实现此协议"""

    async def complete(
        self,
        messages: list[LLMMessage],
        tools: list[LLMTool] | None = None,
        **kwargs,
    ) -> LLMResponse:
        ...


class LLMClient:
    """模型无关的 LLM 调用客户端"""

    def __init__(self, adapter: LLMAdapter):
        self._adapter = adapter

    async def complete(
        self,
        messages: list[LLMMessage],
        tools: list[LLMTool] | None = None,
        **kwargs,
    ) -> LLMResponse:
        return await self._adapter.complete(messages, tools=tools, **kwargs)

    async def complete_sync(
        self,
        messages: list[LLMMessage],
        tools: list[LLMTool] | None = None,
        **kwargs,
    ) -> LLMResponse:
        """同步包装，内部仍是异步调用"""
        return await self.complete(messages, tools=tools, **kwargs)
