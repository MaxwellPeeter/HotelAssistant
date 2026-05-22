import asyncio
import json
import logging
import time
from contextlib import nullcontext

from src.config import settings
from src.skills.base import Task, TaskResult, SkillResult
from src.skills.registry import SkillRegistry
from src.safety.validator import SafetyValidator, HookResult
from src.telemetry.span import SpanKind


logger = logging.getLogger("hotel.dispatch")

class Dispatcher:
    def __init__(
        self,
        skill_registry: SkillRegistry,
        safety_validator: SafetyValidator,
        max_retries: int = None,
        telemetry=None,
    ):
        if max_retries is None:
            max_retries = settings.max_retries_per_task
        self._registry = skill_registry
        self._safety = safety_validator
        self._max_retries = max_retries
        self._telemetry = telemetry

    async def dispatch(self, tasks: list[Task], session: dict, request_id: str = "", tracer=None) -> list[TaskResult]:
        logger.info("req=%s | task_count=%d | dispatch_mode=parallel", request_id, len(tasks))
        results = await asyncio.gather(
            *[self._execute_with_retry(t, session, request_id, tracer) for t in tasks],
            return_exceptions=True,
        )
        return [
            r if not isinstance(r, Exception) else TaskResult(status="failed", reason=str(r))
            for r in results
        ]

    async def _execute_with_retry(self, task: Task, session: dict, request_id: str = "", tracer=None) -> TaskResult:
        skill = self._registry.get(task.skill)
        if skill is None:
            logger.warning("req=%s | unknown_skill | skill=%s", request_id, task.skill)
            if tracer is not None and hasattr(tracer, 'accumulate_metric'):
                root = getattr(tracer, 'current_trace', None)
                if root:
                    tracer.accumulate_metric(root.trace_id, "tool_errors", 1)
            return TaskResult(status="blocked", reason=f"Unknown skill: {task.skill}")

        logger.debug("req=%s | task executing | skill=%s | intent=%s | target=%s",
                     request_id, task.skill, task.intent, task.target)

        if tracer:
            task_span_ctx = tracer.span(f"task:{task.skill}", SpanKind.AGENT)
        else:
            task_span_ctx = nullcontext()

        with task_span_ctx as task_span:
            if task_span:
                task_span.set_attribute("intent", task.intent)
                task_span.set_attribute("target", task.target)

            for attempt in range(self._max_retries + 1):
                # Always run hooks deterministically first
                pre_result = self._run_pre_hooks(skill, task)

                # If tracer is set, re-run hooks individually ONLY for span creation (ignore their results)
                if tracer:
                    for hook in skill.pre_hooks:
                        with tracer.span("guard:pre", SpanKind.GUARDRAIL) as gs:
                            t_hook = time.time()
                            result = hook(task)
                            gs.set_attribute("hook", hook.__name__)
                            gs.set_attribute("exit_code", result.exit_code)
                            gs.set_attribute("latency_us", int((time.time() - t_hook) * 1_000_000))
                            if result.exit_code == 2:
                                gs.set_attribute("status", "blocked")
                                gs.add_event("blocked", reason=result.message)

                if self._telemetry:
                    self._telemetry.record_hook_result("pre", pre_result.exit_code)
                if pre_result.exit_code == 2:
                    logger.warning("req=%s | pre_hook_blocked | skill=%s | reason=%s",
                                   request_id, task.skill, pre_result.message)
                    if tracer is not None and hasattr(tracer, 'accumulate_metric'):
                        root = getattr(tracer, 'current_trace', None)
                        if root:
                            tracer.accumulate_metric(root.trace_id, "tool_errors", 1)
                    return TaskResult(status="blocked", reason=pre_result.message)
                if pre_result.exit_code == 1:
                    task.warnings.append(pre_result.message)
                if pre_result.exit_code == 0:
                    logger.debug("req=%s | pre_hooks_passed | skill=%s", request_id, task.skill)

                try:
                    # Strip session to task-relevant fields only — no history
                    task_session = {
                        "room_id": session.get("room_id", ""),
                        "lang": session.get("lang", "zh"),
                        "ordering_state": session.get("ordering_state"),
                    } if isinstance(session, dict) else {"room_id": "", "lang": "zh"}
                    output = await skill.execute(task, task_session, request_id=request_id, tracer=tracer)
                    if self._telemetry:
                        self._telemetry.record_tool_call(task.skill, True)
                except Exception as e:
                    if attempt < self._max_retries:
                        if self._telemetry:
                            self._telemetry.record_retry(attempt, str(e) if attempt > 0 else "unknown")
                        logger.warning("req=%s | retry | skill=%s | attempt=%d | reason=%s",
                                       request_id, task.skill, attempt + 1, str(e))
                        continue
                    if tracer is not None and hasattr(tracer, 'accumulate_metric'):
                        root = getattr(tracer, 'current_trace', None)
                        if root:
                            tracer.accumulate_metric(root.trace_id, "tool_errors", 1)
                    return TaskResult(status="failed", reason=str(e))

                # Always run hooks deterministically first
                post_result = self._run_post_hooks(skill, output, task)

                # If tracer is set, re-run hooks individually ONLY for span creation
                if tracer:
                    for hook in skill.post_hooks:
                        with tracer.span("guard:post", SpanKind.GUARDRAIL) as gs:
                            result = hook(output, task)
                            gs.set_attribute("hook", hook.__name__)
                            gs.set_attribute("exit_code", result.exit_code)

                if post_result.exit_code == 2:
                    if attempt < self._max_retries:
                        logger.warning("req=%s | retry | skill=%s | attempt=%d | reason=%s",
                                       request_id, task.skill, attempt + 1, post_result.message)
                        continue
                    if tracer is not None and hasattr(tracer, 'accumulate_metric'):
                        root = getattr(tracer, 'current_trace', None)
                        if root:
                            tracer.accumulate_metric(root.trace_id, "tool_errors", 1)
                    return TaskResult(status="failed", reason=post_result.message)

                logger.info("req=%s | skill_executed | skill=%s | status=success | commands=%d",
                            request_id, task.skill, len(output.commands))
                logger.debug("req=%s | skill_result | reply_text=%s | commands=%s",
                             request_id, output.reply_text,
                             json.dumps(output.commands, ensure_ascii=False))
                result_output = {
                    "reply_text": output.reply_text,
                    "commands": output.commands,
                }
                if output.ordering_state is not None:
                    result_output["ordering_state"] = output.ordering_state
                return TaskResult(status="success", output=result_output)

        if tracer is not None and hasattr(tracer, 'accumulate_metric'):
            root = getattr(tracer, 'current_trace', None)
            if root:
                tracer.accumulate_metric(root.trace_id, "tool_errors", 1)
        logger.error("req=%s | skill_failed | skill=%s | reason=%s",
                     request_id, task.skill,
                     f"max_retries({self._max_retries}) exceeded")
        return TaskResult(status="failed", reason=f"Max retries ({self._max_retries}) exceeded")

    def _run_pre_hooks(self, skill, task: Task) -> HookResult:
        for hook in skill.pre_hooks:
            result = hook(task)
            if result.exit_code != 0:
                return result
        return HookResult(exit_code=0)

    def _run_post_hooks(self, skill, output: SkillResult, task: Task) -> HookResult:
        for hook in skill.post_hooks:
            result = hook(output, task)
            if result.exit_code != 0:
                return result
        return HookResult(exit_code=0)
