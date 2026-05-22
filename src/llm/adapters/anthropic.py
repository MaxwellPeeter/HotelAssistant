import json
import logging
import httpx
from src.llm.types import LLMMessage, LLMResponse, LLMTool, LLMUsage

logger = logging.getLogger("hotel.llm")


class AnthropicAdapter:
    """Anthropic Claude API 适配器"""

    def __init__(self, model: str, api_key: str, base_url: str = "",
                 max_tokens: int = 4096, http_timeout: int = 60):
        self.model = model
        self.api_key = api_key
        self.base_url = base_url or "https://api.anthropic.com"
        self._max_tokens = max_tokens
        self._client = httpx.AsyncClient(timeout=http_timeout)

    def _build_headers(self) -> dict:
        return {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }

    def _build_request_body(
        self,
        messages: list[LLMMessage],
        tools: list[LLMTool] | None = None,
        max_tokens: int = 4096,
    ) -> dict:
        system_parts = []
        user_messages = []
        for m in messages:
            if m.role == "system":
                system_parts.append(m.content)
            else:
                user_messages.append({"role": m.role, "content": m.content})

        body = {
            "model": self.model,
            "max_tokens": max_tokens,
            "messages": user_messages,
        }
        if system_parts:
            body["system"] = "\n".join(system_parts)
        if tools:
            body["tools"] = [
                {
                    "name": t.name,
                    "description": t.description,
                    "input_schema": t.parameters,
                }
                for t in tools
            ]
        return body

    async def complete(
        self,
        messages: list[LLMMessage],
        tools: list[LLMTool] | None = None,
        **kwargs,
    ) -> LLMResponse:
        body = self._build_request_body(messages, tools=tools)
        logger.debug("request_body | %s", json.dumps(body, ensure_ascii=False, default=str))
        try:
            response = await self._client.post(
                f"{self.base_url}/v1/messages",
                headers=self._build_headers(),
                json=body,
            )
        except httpx.TimeoutException:
            logger.error("api_timeout | model=%s", self.model)
            raise RuntimeError(f"LLM API timeout after {self._client.timeout}s")
        if response.status_code != 200:
            error_msg = f"Anthropic API error {response.status_code}: {response.text[:500]}"
            logger.error("api_error | status=%d | body=%s", response.status_code, response.text[:500])
            raise RuntimeError(error_msg)

        data = response.json()
        logger.debug("response_body | %s", json.dumps(data, ensure_ascii=False, default=str))
        content_parts = []
        tool_calls = []
        for block in data.get("content", []):
            if block.get("type") == "text":
                content_parts.append(block.get("text", ""))
            elif block.get("type") == "tool_use":
                tool_calls.append({
                    "id": block.get("id", ""),
                    "name": block.get("name", ""),
                    "input": block.get("input", {}),
                })

        content = "\n".join(content_parts)
        if tool_calls:
            content = json.dumps({"text": content, "tool_calls": tool_calls}, ensure_ascii=False)

        usage_raw = data.get("usage", {})
        usage = LLMUsage(
            prompt_tokens=usage_raw.get("input_tokens", 0),
            completion_tokens=usage_raw.get("output_tokens", 0),
        )
        return LLMResponse(
            content=content,
            usage=usage,
            model=data.get("model", self.model),
            finish_reason=data.get("stop_reason", "stop"),
        )
