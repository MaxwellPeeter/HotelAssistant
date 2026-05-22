import json
from src.skills.base import Skill, Task, SkillResult
from src.skills.ordering.tools import (
    BrowseMenuTool, AddToCartTool, RemoveFromCartTool, ViewCartTool,
    ModifyQuantityTool, AddNoteTool, ConfirmOrderTool, CancelOrderTool,
    ConfigureMealSetTool,
)
from src.skills.ordering.hooks_pre import check_ordering_bounds
from src.skills.ordering.hooks_post import validate_output_schema
from src.skills.ordering.knowledge import MENU_EXPRESS, MENU_BEVERAGE, BREAKFAST_SETS
from src.telemetry.span import SpanKind


class OrderingSkill(Skill):
    name = "room-ordering"
    description = (
        "Browse menu, order food and beverages, configure meal sets "
        "(breakfast combos with options), manage cart, add notes, "
        "confirm order. Use when guest wants room service dining."
    )
    allowed_tools = ["browse_menu", "add_to_cart", "remove_from_cart", "view_cart",
                     "modify_quantity", "add_note", "confirm_order", "cancel_order",
                     "configure_meal_set"]

    def __init__(self, llm_client):
        super().__init__()
        self._llm = llm_client
        self.pre_hooks = [check_ordering_bounds]
        self.post_hooks = [validate_output_schema]
        self.tools = [
            BrowseMenuTool(), AddToCartTool(), RemoveFromCartTool(),
            ViewCartTool(), ModifyQuantityTool(), AddNoteTool(),
            ConfirmOrderTool(), CancelOrderTool(), ConfigureMealSetTool(),
        ]
        self.prompt = f"""你是酒店客房点餐专家。Handle guest food orders in any language.

## Express Menu / 快捷菜单
{json.dumps(MENU_EXPRESS, ensure_ascii=False, indent=2)}

## Beverages / 饮料
{json.dumps(MENU_BEVERAGE, ensure_ascii=False, indent=2)}

## Breakfast Sets / 早餐套餐
{json.dumps(BREAKFAST_SETS, ensure_ascii=False, indent=2)}

## Multi-Step Ordering State
If session_context contains "ordering_state" with active=true:
- current_step: current configuration step index (0-based)
- set_type: which breakfast set
- choices_made: choices so far
- Read the guest's message as the answer to the CURRENT step's question
- Advance to next step
- If all steps done, confirm order
- set_index/total_sets for multi-set ordering

## Rules
1. Reply in SAME LANGUAGE as guest
2. Fast order: "海南鸡饭" → add directly, ask "确认下单吗？"
3. Number order: "5号餐" → match by menu position, add directly
4. Breakfast set: guide step by step, one option at a time
5. Multi-set: after first configured, ask "第二份要一样的还是不同配置?"
6. Cart operations: view/add/remove/modify/cancel before confirming
7. Notes: "少盐/加冰/去冰" → add note before confirming
8. Ambiguity: if name matches multiple items, ask which one
9. Confirm before placing order
10. Multi-step: when ordering_state is active, ONLY process the current step.
    Reply with the NEXT question until all steps complete.
    Guest replies like "一样"/"same" → copy previous set config.
    Guest replies like "算了"/"cancel" → clear ordering_state.

## Output
JSON: {{"reply_text": "...", "commands": [{{"action": "...", "params": {{...}}}}], "ordering_state": {{...}}, "source_skill": "room-ordering"}}"""

    async def execute(self, task: Task, session_context: dict, request_id: str = "", tracer=None) -> SkillResult:
        from src.llm.types import LLMMessage
        ordering_state = session_context.get("ordering_state")
        messages = [
            LLMMessage(role="system", content=self.prompt),
            LLMMessage(role="user", content=json.dumps({
                "intent": task.intent, "target": task.target,
                "params": task.params, "session": session_context,
                "ordering_state": ordering_state,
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
            return SkillResult(
                reply_text=data.get("reply_text", ""),
                commands=data.get("commands", []),
                ordering_state=data.get("ordering_state"),
            )
        except json.JSONDecodeError:
            return SkillResult(reply_text="抱歉，点餐系统暂时无法处理", commands=[])
