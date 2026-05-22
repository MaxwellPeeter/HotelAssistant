import json
import logging

from src.config import settings
from src.llm.client import LLMClient
from src.llm.types import LLMMessage, LLMTool, LLMResponse
from src.telemetry.loop_detector import LoopDetector
from src.telemetry.span import SpanKind

logger = logging.getLogger("hotel.tool_loop")


async def run_tool_loop(
    llm_client: LLMClient,
    messages: list[LLMMessage],
    tools: list[LLMTool],
    tool_handlers: dict,
    max_iterations: int = None,
    request_id: str = "",
    tracer=None,
) -> str:
    if max_iterations is None:
        max_iterations = settings.tool_loop_max_iterations
    """
    ReAct-style tool-use loop.

    Calls LLM with tools. If response has tool_use blocks, executes tools,
    feeds results back, and repeats until text-only response.

    Returns: final text content from LLM
    """
    loop_detector = LoopDetector()  # per-request instance, no shared state
    iteration = 0
    working_messages = list(messages)  # copy to avoid mutating input
    response: LLMResponse | None = None

    while iteration < max_iterations:
        iteration += 1

        # LLM call with optional span
        if tracer:
            with tracer.span(f"llm:iter{iteration}", SpanKind.LLM) as llm_span:
                llm_span.set_attribute("iteration", iteration)
                try:
                    response = await llm_client.complete(working_messages, tools=tools, request_id=request_id)
                except RuntimeError as e:
                    logger.error("req=%s | llm_call_failed | error=%s", request_id, str(e))
                    if iteration == 1:
                        return json.dumps({"reply_text": "服务暂时不可用，请稍后再试", "commands": []}, ensure_ascii=False)
                    return response.content if 'response' in dir() else ""
                llm_span.set_attribute("prompt_tokens", response.usage.prompt_tokens)
                llm_span.set_attribute("completion_tokens", response.usage.completion_tokens)
                model = getattr(llm_client._adapter, 'model', '?') if hasattr(llm_client, '_adapter') else '?'
                llm_span.set_attribute("model", model)
        else:
            try:
                response = await llm_client.complete(working_messages, tools=tools, request_id=request_id)
            except RuntimeError as e:
                logger.error("req=%s | llm_call_failed | error=%s", request_id, str(e))
                if iteration == 1:
                    return json.dumps({"reply_text": "服务暂时不可用，请稍后再试", "commands": []}, ensure_ascii=False)
                return response.content if 'response' in dir() else ""

        # Accumulate metrics after LLM call
        if tracer is not None and hasattr(tracer, 'accumulate_metric'):
            root = getattr(tracer, 'current_trace', None)
            if root:
                tracer.accumulate_metric(root.trace_id, "total_llm_calls", 1)
                tracer.accumulate_metric(root.trace_id, "total_prompt_tokens", response.usage.prompt_tokens)
                tracer.accumulate_metric(root.trace_id, "total_completion_tokens", response.usage.completion_tokens)

        # Parse response for tool calls
        tool_calls = _extract_tool_calls(response)
        logger.debug("req=%s | iteration=%d | tool_calls_detected=%d", request_id, iteration, len(tool_calls))

        if not tool_calls:
            logger.info("req=%s | iteration=%d | tool_calls_detected=0 | final_response=true", request_id, iteration)
            # No tool calls -- this is the final text response
            return response.content

        # Check for loops BEFORE executing tools
        for tc in tool_calls:
            sig = f"{tc['name']}:{hash(json.dumps(tc['input'], sort_keys=True))}"
            if loop_detector.check(sig):
                logger.warning("req=%s | loop_detected | signature=%s | iteration=%d",
                               request_id, sig, iteration)
                return response.content  # break the loop, return current content

        # Append assistant's tool_use message
        tool_use_content = []
        for tc in tool_calls:
            tool_use_content.append({
                "type": "tool_use",
                "id": tc["id"],
                "name": tc["name"],
                "input": tc["input"],
            })
        working_messages.append(
            LLMMessage(role="assistant", content=json.dumps(tool_use_content, ensure_ascii=False))
        )

        # Execute each tool and append results
        tool_results = []
        for tc in tool_calls:
            handler = tool_handlers.get(tc["name"])
            logger.debug("req=%s | executing_tool | name=%s | args=%s",
                        request_id, tc["name"], json.dumps(tc["input"], ensure_ascii=False)[:500])
            if tracer:
                with tracer.span(f"tool:{tc['name']}", SpanKind.TOOL) as tool_span:
                    tool_span.set_attribute("tool_name", tc["name"])
                    tool_span.set_attribute("args", json.dumps(tc["input"], ensure_ascii=False))
                    handler = tool_handlers.get(tc["name"])
                    if handler:
                        result = await handler(tc["input"])
                        tool_span.set_attribute("success", True)
                        tool_span.add_event("tool_result", result=json.dumps(result, ensure_ascii=False)[:500])
                    else:
                        tool_span.set_attribute("success", False)
                        tool_span.add_event("error", reason=f"Unknown tool: {tc['name']}")
            else:
                if handler:
                    result = await handler(tc["input"])

            # Accumulate metrics for actual tool execution
            if tracer is not None and hasattr(tracer, 'accumulate_metric'):
                root = getattr(tracer, 'current_trace', None)
                if root:
                    if handler:
                        tracer.accumulate_metric(root.trace_id, "tool_calls", 1)
                    else:
                        tracer.accumulate_metric(root.trace_id, "tool_errors", 1)

            if handler:
                logger.debug("req=%s | tool_result | name=%s | result=%s",
                            request_id, tc["name"], json.dumps(result, ensure_ascii=False)[:500])
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": tc["id"],
                    "content": json.dumps(result, ensure_ascii=False),
                })
            else:
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": tc["id"],
                    "content": json.dumps({"error": f"Unknown tool: {tc['name']}"}),
                })
        working_messages.append(
            LLMMessage(role="user", content=json.dumps(tool_results, ensure_ascii=False))
        )

    # Max iterations reached -- return last text if any
    logger.warning("req=%s | max_iterations=%d | exceeded=true | last_content=%s",
                   request_id, max_iterations, response.content[:500] if response else "")
    return response.content if response else ""


def _extract_tool_calls(response: LLMResponse) -> list[dict]:
    """Extract tool_use blocks from LLM response"""
    if not response.content:
        return []
    try:
        data = json.loads(response.content)
        if isinstance(data, dict) and "tool_calls" in data:
            return data["tool_calls"]
    except (json.JSONDecodeError, TypeError) as e:
        logger.debug("_extract_tool_calls: non-JSON or invalid response | content=%s | error=%s",
                     response.content[:200], str(e))
    return []
