import json
from src.skills.base import Skill, Task, SkillResult
from src.telemetry.span import SpanKind


class ChitchatSkill(Skill):
    name = "chitchat"
    description = (
        "Casual conversation, greetings, thanks, small talk. Use when guest "
        "has no specific service request — just chatting. Acts as fallback."
    )
    allowed_tools = []

    def __init__(self, llm_client):
        super().__init__()
        self._llm = llm_client
        self.pre_hooks = []
        self.post_hooks = []
        self.tools = []
        self.prompt = """你是酒店友好管家。进行自然的社交对话。

You are a friendly hotel concierge. Engage in natural conversation.
Be warm, professional, and match the guest's language.

## Rules
1. Reply in guest's language
2. If guest suddenly makes a specific request, guide them toward the appropriate service
3. Keep replies conversational and warm, consistent with hotel service tone
4. For "good night/sleep/晚安/早唞", also trigger night mode awareness

## Output
JSON: {"reply_text": "...", "commands": [], "source_skill": "chitchat"}"""

    async def execute(self, task: Task, session_context: dict, request_id: str = "", tracer=None) -> SkillResult:
        from src.llm.types import LLMMessage
        messages = [
            LLMMessage(role="system", content=self.prompt),
            LLMMessage(role="user", content=json.dumps({
                "intent": task.intent, "user_text": task.target,
            }, ensure_ascii=False)),
        ]
        if tracer:
            with tracer.span(f"llm:{self.name}", SpanKind.LLM) as llm_span:
                response = await self._llm.complete(messages, request_id=request_id)
                llm_span.set_attribute("prompt_tokens", response.usage.prompt_tokens)
                llm_span.set_attribute("completion_tokens", response.usage.completion_tokens)
                root = getattr(tracer, 'current_trace', None)
                if root:
                    tracer.accumulate_metric(root.trace_id, "total_llm_calls", 1)
                    tracer.accumulate_metric(root.trace_id, "total_prompt_tokens", response.usage.prompt_tokens)
                    tracer.accumulate_metric(root.trace_id, "total_completion_tokens", response.usage.completion_tokens)
        else:
            response = await self._llm.complete(messages, request_id=request_id)
        try:
            data = json.loads(response.content)
            return SkillResult(reply_text=data.get("reply_text", ""), commands=[])
        except json.JSONDecodeError:
            return SkillResult(reply_text="您好！有什么可以帮您的吗？Hello! How may I help you?", commands=[])
