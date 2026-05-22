import json
import logging
import httpx
from src.llm.types import LLMMessage, LLMResponse, LLMTool, LLMUsage

logger = logging.getLogger("hotel.llm")


class DeepSeekAdapter:
    """DeepSeek V4 API adapter using OpenAI-compatible Chat Completions format"""

    def __init__(self, model: str = "deepseek-v4-pro", api_key: str = "", base_url: str = "",
                 max_tokens: int = 4096, http_timeout: int = 120):
        self.model = model
        self.api_key = api_key
        self.base_url = base_url or "https://api.deepseek.com"
        self._max_tokens = max_tokens
        self._client = httpx.AsyncClient(timeout=http_timeout)

    def _build_headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def _build_request_body(self, messages, tools=None, max_tokens=None):
        if max_tokens is None:
            max_tokens = self._max_tokens
        body_messages = []
        for m in messages:
            content = m.content
            # Append JSON constraint to system messages
            if m.role == "system":
                content += "\n\nOutput must be raw JSON without any Markdown code fences or additional text."
            body_messages.append({"role": m.role, "content": content})

        body = {
            "model": self.model,
            "max_tokens": max_tokens,
            "messages": body_messages,
            "thinking": {"type": "disabled"},
            "response_format": {"type": "json_object"},
        }
        if tools:
            body["tools"] = [
                {
                    "type": "function",
                    "function": {
                        "name": t.name,
                        "description": t.description,
                        "parameters": t.parameters,
                    },
                }
                for t in tools
            ]
        return body

    async def complete(
        self, messages: list[LLMMessage], tools: list[LLMTool] | None = None, **kwargs
    ) -> LLMResponse:
        body = self._build_request_body(messages, tools=tools)
        logger.debug("request_body | %s", json.dumps(body, ensure_ascii=False, default=str))
        try:
            response = await self._client.post(
                f"{self.base_url}/chat/completions",
                headers=self._build_headers(),
                json=body,
            )
        except httpx.TimeoutException:
            logger.error("api_timeout | model=%s", self.model)
            raise RuntimeError(f"LLM API timeout after {self._client.timeout}s")
        if response.status_code != 200:
            error_msg = f"DeepSeek API error {response.status_code}: {response.text[:500]}"
            logger.error("api_error | status=%d | body=%s", response.status_code, response.text[:500])
            raise RuntimeError(error_msg)

        data = response.json()
        logger.debug("response_body | %s", json.dumps(data, ensure_ascii=False, default=str))
        choice = data.get("choices", [{}])[0]
        message = choice.get("message", {})

        # Extract text content
        content = message.get("content", "") or ""

        # Extract reasoning/thinking content from DeepSeek V4
        reasoning = message.get("reasoning_content", "")

        # Extract tool calls (OpenAI format)
        raw_tool_calls = message.get("tool_calls", [])
        if raw_tool_calls:
            parsed_tool_calls = []
            for tc in raw_tool_calls:
                func = tc.get("function", {})
                args = {}
                try:
                    args = json.loads(func.get("arguments", "{}"))
                except json.JSONDecodeError:
                    args = {}
                parsed_tool_calls.append({
                    "id": tc.get("id", ""),
                    "name": func.get("name", ""),
                    "input": args,
                })
            content = json.dumps({
                "text": content,
                "tool_calls": parsed_tool_calls,
                "reasoning": reasoning,
            }, ensure_ascii=False)

        usage_raw = data.get("usage", {})
        reasoning_tokens = usage_raw.get("completion_tokens_details", {}).get("reasoning_tokens", 0)
        usage = LLMUsage(
            prompt_tokens=usage_raw.get("prompt_tokens", 0),
            completion_tokens=usage_raw.get("completion_tokens", 0) + reasoning_tokens,
        )
        return LLMResponse(
            content=content,
            usage=usage,
            model=data.get("model", self.model),
            finish_reason=choice.get("finish_reason", "stop"),
        )
