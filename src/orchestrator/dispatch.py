import asyncio

from src.skills.base import Task, TaskResult, SkillResult
from src.skills.registry import SkillRegistry
from src.safety.validator import SafetyValidator, HookResult


class Dispatcher:
    def __init__(
        self,
        skill_registry: SkillRegistry,
        safety_validator: SafetyValidator,
        max_retries: int = 2,
    ):
        self._registry = skill_registry
        self._safety = safety_validator
        self._max_retries = max_retries

    async def dispatch(self, tasks: list[Task], session: dict) -> list[TaskResult]:
        results = await asyncio.gather(
            *[self._execute_with_retry(t, session) for t in tasks],
            return_exceptions=True,
        )
        return [
            r if not isinstance(r, Exception) else TaskResult(status="failed", reason=str(r))
            for r in results
        ]

    async def _execute_with_retry(self, task: Task, session: dict) -> TaskResult:
        skill = self._registry.get(task.skill)
        if skill is None:
            return TaskResult(status="blocked", reason=f"Unknown skill: {task.skill}")

        for attempt in range(self._max_retries + 1):
            pre_result = self._run_pre_hooks(skill, task)
            if pre_result.exit_code == 2:
                return TaskResult(status="blocked", reason=pre_result.message)
            if pre_result.exit_code == 1:
                task.warnings.append(pre_result.message)

            try:
                output = await skill.execute(task, session)
            except Exception as e:
                if attempt < self._max_retries:
                    continue
                return TaskResult(status="failed", reason=str(e))

            post_result = self._run_post_hooks(skill, output, task)
            if post_result.exit_code == 2:
                if attempt < self._max_retries:
                    continue
                return TaskResult(status="failed", reason=post_result.message)

            return TaskResult(status="success", output={
                "reply_text": output.reply_text,
                "commands": output.commands,
            })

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
