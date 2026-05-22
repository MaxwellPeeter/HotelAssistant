from src.llm.types import LLMMessage, LLMResponse, LLMTool, LLMUsage


class AnthropicAdapter:
    """Anthropic Claude API 适配器"""

    def __init__(self, model: str, api_key: str, base_url: str = ""):
        self.model = model
        self.api_key = api_key
        self.base_url = base_url or "https://api.anthropic.com"

    async def complete(
        self,
        messages: list[LLMMessage],
        tools: list[LLMTool] | None = None,
        **kwargs,
    ) -> LLMResponse:
        system_prompt = ""
        user_messages = []
        for m in messages:
            if m.role == "system":
                system_prompt += m.content + "\n"
            else:
                user_messages.append(m)

        # 完整 API 实现在后续 Task 中完成
        return LLMResponse(
            content="",
            model=self.model,
            finish_reason="stop",
        )
