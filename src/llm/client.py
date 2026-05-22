import logging
from typing import Protocol

from src.llm.types import LLMMessage, LLMResponse, LLMTool

logger = logging.getLogger("hotel.llm")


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
        request_id: str = "",
        **kwargs,
    ) -> LLMResponse:
        logger.info("req=%s | calling | model=%s | messages=%d | tools=%d",
                    request_id, getattr(self._adapter, 'model', '?'), len(messages), len(tools or []))
        response = await self._adapter.complete(messages, tools=tools, **kwargs)
        # Strip markdown code fences from response content
        content = response.content
        if content.startswith("```"):
            lines = content.split("\n")
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            content = "\n".join(lines).strip()
            response.content = content
        logger.info("req=%s | response | model=%s | prompt_tokens=%d completion_tokens=%d",
                    request_id, response.model, response.usage.prompt_tokens, response.usage.completion_tokens)
        return response

    async def complete_sync(
        self,
        messages: list[LLMMessage],
        tools: list[LLMTool] | None = None,
        **kwargs,
    ) -> LLMResponse:
        """同步包装，内部仍是异步调用"""
        return await self.complete(messages, tools=tools, **kwargs)
