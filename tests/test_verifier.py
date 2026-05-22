import pytest
from src.orchestrator.verifier import Verifier
from src.safety.validator import SafetyValidator
from src.safety.rules import SAFETY_DENY_LIST, DEVICE_PARAM_BOUNDS
from src.skills.base import TaskResult


@pytest.fixture
def verifier():
    safety = SafetyValidator(SAFETY_DENY_LIST, DEVICE_PARAM_BOUNDS)
    return Verifier(safety_validator=safety)


def test_verifier_passes_valid_results(verifier):
    plan = {"plan_id": "p-001", "tasks": [{"skill": "device", "intent": "turn_off", "target": "light"}]}
    results = [TaskResult(status="success", output={
        "reply_text": "已关灯", "commands": [{"action": "set_light", "params": {"on": False}}]
    })]
    verdict = verifier.verify(plan, results)
    assert verdict["verdict"] == "pass"
    assert "关灯" in verdict["final_response"]["reply"]


def test_verifier_detects_conflict(verifier):
    plan = {"plan_id": "p-001", "tasks": [
        {"skill": "device", "intent": "turn_off", "target": "light"},
        {"skill": "device", "intent": "turn_on", "target": "light"},
    ]}
    results = [
        TaskResult(status="success", output={"reply_text": "关灯", "commands": [{"action": "set_light", "params": {"on": False}}]}),
        TaskResult(status="success", output={"reply_text": "开灯", "commands": [{"action": "set_light", "params": {"on": True}}]}),
    ]
    verdict = verifier.verify(plan, results)
    assert verdict["verdict"] == "fail"
    assert any(i["type"] == "conflict" for i in verdict["issues"])


def test_verifier_rejects_safety_violation(verifier):
    plan = {"plan_id": "p-001", "tasks": [{"skill": "device", "intent": "unlock", "target": "door"}]}
    results = [TaskResult(status="success", output={
        "reply_text": "已开锁", "commands": [{"action": "unlock_door", "params": {}}]
    })]
    verdict = verifier.verify(plan, results)
    assert verdict["verdict"] == "fail"


def test_verifier_assembles_multi_task_reply(verifier):
    plan = {"plan_id": "p-001", "tasks": [
        {"skill": "device", "intent": "turn_off", "target": "light"},
        {"skill": "device", "intent": "set_temp", "target": "ac"},
    ]}
    results = [
        TaskResult(status="success", output={"reply_text": "已关灯", "commands": [{"action": "set_light", "params": {"on": False}}]}),
        TaskResult(status="success", output={"reply_text": "空调已调到24度", "commands": [{"action": "set_ac", "params": {"temperature": 24}}]}),
    ]
    verdict = verifier.verify(plan, results)
    assert verdict["verdict"] == "pass"
    assert len(verdict["final_response"]["commands"]) == 2


def test_verifier_handles_blocked_task(verifier):
    plan = {"plan_id": "p-001", "tasks": [{"skill": "device", "intent": "turn_off", "target": "light"}]}
    results = [TaskResult(status="blocked", reason="Safety violation")]
    verdict = verifier.verify(plan, results)
    assert verdict["verdict"] == "fail"


def test_verifier_handles_empty_results(verifier):
    plan = {"plan_id": "p-001", "tasks": []}
    verdict = verifier.verify(plan, [])
    assert verdict["verdict"] == "fail"
