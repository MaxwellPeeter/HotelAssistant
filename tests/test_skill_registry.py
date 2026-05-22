import pytest
from src.skills.base import Skill, Tool, SkillResult, Task, TaskResult


class FakeTool(Tool):
    name = "fake_tool"
    description = "A fake tool for testing"


def test_tool_definition():
    assert FakeTool.name == "fake_tool"
    assert "fake" in FakeTool.description


def test_tool_to_llm_tool():
    fake = FakeTool()
    llm_tool = fake.to_llm_tool()
    assert llm_tool.name == "fake_tool"
    assert llm_tool.description == "A fake tool for testing"


def test_task_creation():
    task = Task(skill="device", intent="turn_off", target="light", params={"on": False})
    assert task.skill == "device"
    assert task.intent == "turn_off"
    assert task.confidence == 1.0


def test_task_result_success():
    result = TaskResult(status="success", output={"reply_text": "已完成"})
    assert result.status == "success"
    assert result.output["reply_text"] == "已完成"


def test_skill_result_creation():
    sr = SkillResult(reply_text="已开灯", commands=[{"action": "set_light"}])
    assert sr.reply_text == "已开灯"
    assert len(sr.commands) == 1
