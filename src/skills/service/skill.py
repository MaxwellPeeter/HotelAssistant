import json
from src.skills.base import Skill, Task, SkillResult
from src.skills.service.tools import (
    CallServiceTool, AddDeliveryItemTool, SetAlarmTool,
    QueryAlarmTool, CancelAlarmTool, ReportRepairTool,
)
from src.skills.service.hooks_pre import check_service_safety
from src.skills.service.hooks_post import validate_output_schema
from src.skills.service.knowledge import SERVICE_TYPES, DELIVERY_ITEMS, REPAIR_TYPES
from src.telemetry.span import SpanKind


class ServiceSkill(Skill):
    name = "service-request"
    description = (
        "Call hotel services (front desk, housekeeping, concierge, "
        "maintenance, manager, laundry), request item delivery "
        "(water, towels, toiletries), set/cancel wake-up alarms, and "
        "report equipment faults. Use when guest needs staff assistance."
    )
    allowed_tools = ["call_service", "add_delivery_item", "set_alarm", "query_alarm", "cancel_alarm", "report_repair"]

    def __init__(self, llm_client):
        super().__init__()
        self._llm = llm_client
        self.pre_hooks = [check_service_safety]
        self.post_hooks = [validate_output_schema]
        self.tools = [
            CallServiceTool(), AddDeliveryItemTool(), SetAlarmTool(),
            QueryAlarmTool(), CancelAlarmTool(), ReportRepairTool(),
        ]
        self.prompt = self._build_prompt()

    def _build_prompt(self):
        return f"""你是酒店服务请求专家。Handle guest service requests in any language.

## Services
{json.dumps(SERVICE_TYPES, ensure_ascii=False, indent=2)}

## Delivery Items
{json.dumps(DELIVERY_ITEMS, ensure_ascii=False, indent=2)}

## Repair Types
{json.dumps(REPAIR_TYPES, ensure_ascii=False)}

## Rules
1. Reply in SAME LANGUAGE as guest input
2. Delivery: confirm items one by one, confirm order before sending
3. Alarm: within 24 hours only. If beyond, say "抱歉，闹钟只能在24小时内设置"
4. Repair: log fault type, tell guest repair staff will contact them

## Output
JSON: {{"reply_text": "...", "commands": [{{"action": "...", "params": {{...}}}}], "source_skill": "service-request"}}"""

    async def execute(self, task: Task, session_context: dict, request_id: str = "", tracer=None) -> SkillResult:
        from src.llm.types import LLMMessage
        messages = [
            LLMMessage(role="system", content=self.prompt),
            LLMMessage(role="user", content=json.dumps({
                "intent": task.intent, "target": task.target,
                "params": task.params, "session": session_context,
            }, ensure_ascii=False)),
        ]
        if tracer:
            with tracer.span(f"llm:{self.name}", SpanKind.LLM) as llm_span:
                response = await self._llm.complete(messages, tools=self.get_tools_for_llm(), request_id=request_id)
                llm_span.set_attribute("prompt_tokens", response.usage.prompt_tokens)
                llm_span.set_attribute("completion_tokens", response.usage.completion_tokens)
                root = getattr(tracer, 'current_trace', None)
                if root:
                    tracer.accumulate_metric(root.trace_id, "total_llm_calls", 1)
                    tracer.accumulate_metric(root.trace_id, "total_prompt_tokens", response.usage.prompt_tokens)
                    tracer.accumulate_metric(root.trace_id, "total_completion_tokens", response.usage.completion_tokens)
        else:
            response = await self._llm.complete(messages, tools=self.get_tools_for_llm(), request_id=request_id)
        try:
            data = json.loads(response.content)
            return SkillResult(reply_text=data.get("reply_text", ""), commands=data.get("commands", []))
        except json.JSONDecodeError:
            return SkillResult(reply_text="Sorry, unable to process this request", commands=[])
