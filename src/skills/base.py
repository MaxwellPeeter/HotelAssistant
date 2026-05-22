from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from src.llm.types import LLMTool
from src.safety.validator import HookResult


@dataclass
class Task:
    """Coordinator 生成的单个任务"""
    skill: str
    intent: str
    target: str = ""
    params: dict = field(default_factory=dict)
    confidence: float = 1.0
    warnings: list[str] = field(default_factory=list)


@dataclass
class TaskResult:
    """Skill 执行结果"""
    status: str  # "success" | "blocked" | "failed"
    output: dict | None = None
    reason: str = ""
    last_output: dict | None = None


@dataclass
class SkillResult:
    """Skill 执行后返回的完整结果"""
    reply_text: str
    commands: list[dict] = field(default_factory=list)
    ordering_state: dict | None = None


class Tool:
    """Skill 可调用的工具基类"""
    name: str = ""
    description: str = ""
    parameters: dict = {}
    is_readonly: bool = False

    def to_llm_tool(self) -> LLMTool:
        return LLMTool(
            name=self.name,
            description=self.description,
            parameters=self.parameters,
        )

    async def execute(self, params: dict) -> dict:
        raise NotImplementedError


class Skill:
    """Skill 基类"""
    name: str = ""
    description: str = ""
    allowed_tools: list[str] = []
    pre_hooks: list[Callable[[Task], HookResult]] = []
    post_hooks: list[Callable[[SkillResult, Task], HookResult]] = []
    tools: list[Tool] = []
    prompt: str = ""
    model: str = "default"

    def get_tools_for_llm(self) -> list[LLMTool]:
        return [t.to_llm_tool() for t in self.tools]

    async def execute(self, task: Task, session_context: dict, **kwargs) -> SkillResult:
        """子类覆写此方法实现具体 Skill 逻辑"""
        raise NotImplementedError
