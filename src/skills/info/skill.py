import json
from src.skills.base import Skill, Task, SkillResult
from src.skills.info.tools import QueryFacilityTool, QueryNearbyTool, QueryWeatherTool, QueryTimeTool
from src.skills.info.knowledge import HOTEL_FACILITIES, NEARBY_PLACES
from src.safety.validator import HookResult
from src.telemetry.span import SpanKind


def validate_info_output(output, task) -> HookResult:
    if not output.reply_text:
        return HookResult(exit_code=2, message="reply_text required")
    return HookResult(exit_code=0)


class InfoSkill(Skill):
    name = "info-query"
    description = (
        "Query weather, time, date, hotel facilities (pool, gym, restaurant, "
        "kids room, meeting room, laundry, lounge, breakfast), and nearby "
        "recommendations (shopping, attractions, dining). Use when guest "
        "asks about information, not actions."
    )
    allowed_tools = ["query_facility", "query_nearby", "query_weather", "query_time"]

    def __init__(self, llm_client):
        super().__init__()
        self._llm = llm_client
        self.pre_hooks = []
        self.post_hooks = [validate_info_output]
        self.tools = [QueryFacilityTool(), QueryNearbyTool(), QueryWeatherTool(), QueryTimeTool()]
        self.prompt = f"""你是酒店信息查询专家。Answer guest questions about hotel and nearby places.

## Hotel Facilities
{json.dumps(HOTEL_FACILITIES, ensure_ascii=False, indent=2)}

## Nearby
{json.dumps(NEARBY_PLACES, ensure_ascii=False, indent=2)}

## Rules
1. Reply in SAME LANGUAGE as guest
2. Include floor, hours, and distance in your answer
3. If guest asks category (shopping/food), recommend from the list
4. If not in the list, say you don't know honestly

## Output
JSON: {{"reply_text": "...", "commands": [], "source_skill": "info-query"}}"""

    async def execute(self, task: Task, session_context: dict, request_id: str = "", tracer=None) -> SkillResult:
        from src.llm.types import LLMMessage
        messages = [
            LLMMessage(role="system", content=self.prompt),
            LLMMessage(role="user", content=json.dumps({
                "intent": task.intent, "target": task.target, "params": task.params,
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
            return SkillResult(reply_text="Sorry, I couldn't find that information", commands=[])
