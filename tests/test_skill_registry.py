import pytest
from src.skills.base import Skill, Tool, SkillResult, Task, TaskResult
from src.skills.registry import SkillRegistry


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


class MockSkill(Skill):
    name = "mock-skill"
    description = "A mock skill for testing registry"


def test_registry_register_and_get():
    registry = SkillRegistry()
    skill = MockSkill()
    registry.register(skill)
    assert registry.get("mock-skill") is skill


def test_registry_get_missing():
    registry = SkillRegistry()
    assert registry.get("nonexistent") is None


def test_registry_list_descriptions():
    registry = SkillRegistry()
    registry.register(MockSkill())
    descriptions = registry.get_descriptions()
    assert len(descriptions) == 1
    assert descriptions[0]["name"] == "mock-skill"


def test_registry_descriptions_for_prompt():
    registry = SkillRegistry()
    registry.register(MockSkill())
    text = registry.descriptions_for_prompt()
    assert "mock-skill" in text
    assert "mock" in text.lower()


def test_registry_list_all():
    registry = SkillRegistry()
    registry.register(MockSkill())
    assert registry.list_all() == ["mock-skill"]
