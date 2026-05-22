import json

from src.llm.client import LLMClient
from src.llm.types import LLMMessage, LLMTool, LLMResponse


async def run_tool_loop(
    llm_client: LLMClient,
    messages: list[LLMMessage],
    tools: list[LLMTool],
    tool_handlers: dict,
    max_iterations: int = 5,
) -> str:
    """
    ReAct-style tool-use loop.

    Calls LLM with tools. If response has tool_use blocks, executes tools,
    feeds results back, and repeats until text-only response.

    Returns: final text content from LLM
    """
    iteration = 0
    working_messages = list(messages)  # copy to avoid mutating input
    response: LLMResponse | None = None

    while iteration < max_iterations:
        iteration += 1
        response = await llm_client.complete(working_messages, tools=tools)

        # Parse response for tool calls
        tool_calls = _extract_tool_calls(response)

        if not tool_calls:
            # No tool calls -- this is the final text response
            return response.content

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
            if handler:
                result = await handler(tc["input"])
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
    return response.content if response else ""


def _extract_tool_calls(response: LLMResponse) -> list[dict]:
    """Extract tool_use blocks from LLM response"""
    if not response.content:
        return []
    try:
        data = json.loads(response.content)
        if isinstance(data, dict) and "tool_calls" in data:
            return data["tool_calls"]
    except (json.JSONDecodeError, TypeError):
        pass
    return []
