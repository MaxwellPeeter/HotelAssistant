from src.telemetry.tracer import Tracer


class TelemetryCollector:
    """收集 PEV 各阶段事件并写入 Trace"""

    def __init__(self, tracer: Tracer):
        self._tracer = tracer

    def record_llm_call(self, model: str, prompt_tokens: int, completion_tokens: int):
        root = self._tracer.current_trace
        if root:
            root.attributes["llm_model"] = model
            root.attributes.setdefault("total_prompt_tokens", 0)
            root.attributes.setdefault("total_completion_tokens", 0)
            root.attributes["total_prompt_tokens"] += prompt_tokens
            root.attributes["total_completion_tokens"] += completion_tokens
            root.attributes.setdefault("total_llm_calls", 0)
            root.attributes["total_llm_calls"] += 1

    def record_tool_call(self, tool_name: str, success: bool):
        root = self._tracer.current_trace
        if root:
            root.attributes.setdefault("tool_calls", 0)
            root.attributes["tool_calls"] += 1
            if not success:
                root.attributes.setdefault("tool_errors", 0)
                root.attributes["tool_errors"] += 1

    def record_hook_result(self, hook_name: str, exit_code: int):
        root = self._tracer.current_trace
        if root:
            root.add_event("hook_result", hook=hook_name, exit_code=exit_code)

    def record_retry(self, attempt: int, reason: str):
        root = self._tracer.current_trace
        if root:
            root.add_event("retry", attempt=attempt, reason=reason)
            root.attributes.setdefault("retry_count", 0)
            root.attributes["retry_count"] += 1

    def record_final(self, verdict: str, total_latency_ms: float):
        root = self._tracer.current_trace
        if root:
            root.attributes["verdict"] = verdict
            root.attributes["total_latency_ms"] = total_latency_ms
