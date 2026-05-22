import json
import pytest
from src.skills.base import Task
from src.skills.device.skill import DeviceSkill
from src.skills.registry import SkillRegistry
from src.llm.client import LLMClient
from src.llm.types import LLMResponse
from src.orchestrator.coordinator import Coordinator
from src.orchestrator.dispatch import Dispatcher
from src.orchestrator.verifier import Verifier
from src.safety.validator import SafetyValidator
from src.safety.rules import SAFETY_DENY_LIST, DEVICE_PARAM_BOUNDS
from src.session.store import Session, SessionStore
from src.telemetry.tracer import Tracer
from src.telemetry.collector import TelemetryCollector


class IntegrationStubAdapter:
    call_count = 0

    async def complete(self, messages, tools=None, **kwargs):
        self.call_count += 1
        if self.call_count == 1:
            return LLMResponse(
                content=json.dumps({
                    "plan_id": "p-integration-001",
                    "lang": "zh",
                    "tasks": [{"skill": "device-control", "intent": "turn_off", "target": "light", "params": {}}],
                    "context_refs": {"room_scope": "current_room"},
                }, ensure_ascii=False),
                model="stub",
            )
        return LLMResponse(
            content=json.dumps({
                "reply_text": "正在为您关灯",
                "commands": [{"action": "set_light", "params": {"on": False}}],
            }, ensure_ascii=False),
            model="stub",
        )


@pytest.fixture
def pipeline(fake_redis):
    adapter = IntegrationStubAdapter()
    llm_client = LLMClient(adapter=adapter)
    registry = SkillRegistry()
    registry.register(DeviceSkill(llm_client=llm_client))
    safety = SafetyValidator(SAFETY_DENY_LIST, DEVICE_PARAM_BOUNDS)
    coordinator = Coordinator(llm_client=llm_client, skill_registry=registry)
    dispatcher = Dispatcher(skill_registry=registry, safety_validator=safety, max_retries=2)
    verifier = Verifier(safety_validator=safety)
    session_store = SessionStore(redis_client=fake_redis)
    return {
        "coordinator": coordinator, "dispatcher": dispatcher,
        "verifier": verifier, "session_store": session_store,
    }


def test_full_pipeline_turn_off_light(pipeline):
    """端到端: 住客说'关灯' → 返回关灯指令"""
    import asyncio

    async def run():
        session = Session(room_id="1206", lang="zh")
        await pipeline["session_store"].save(session)

        plan = await pipeline["coordinator"].plan("关灯", session.to_dict())
        assert plan["plan_id"] != ""
        assert len(plan["tasks"]) == 1

        tasks = [Task(**t) for t in plan["tasks"]]
        results = await pipeline["dispatcher"].dispatch(tasks, session.to_dict())
        assert len(results) == 1
        assert results[0].status == "success"

        verdict = pipeline["verifier"].verify(plan, results)
        assert verdict["verdict"] == "pass"
        assert "关灯" in verdict["final_response"]["reply"]
        assert len(verdict["final_response"]["commands"]) == 1

        session.add_history("user", "关灯")
        session.add_history("assistant", verdict["final_response"]["reply"])
        session.last_skill = "device-control"
        session.last_target = "light"
        await pipeline["session_store"].save(session)
        loaded = await pipeline["session_store"].load("1206")
        assert loaded.last_skill == "device-control"

    asyncio.run(run())


def test_pipeline_with_tracing(pipeline):
    """端到端 + Telemetry"""
    import asyncio

    async def run():
        tracer = Tracer()
        root = tracer.start_trace("1206", "zh")
        collector = TelemetryCollector(tracer)
        session = Session(room_id="1206", lang="zh")

        plan = await pipeline["coordinator"].plan("关灯", session.to_dict())
        tasks = [Task(**t) for t in plan["tasks"]]
        results = await pipeline["dispatcher"].dispatch(tasks, session.to_dict())
        verdict = pipeline["verifier"].verify(plan, results)

        collector.record_final(verdict["verdict"], 500)
        tracer.finish_trace()

        traces = tracer.get_completed_traces()
        assert len(traces) == 1
        assert traces[0]["attributes"]["verdict"] == "pass"

    asyncio.run(run())


def test_pipeline_rejects_dangerous_request(pipeline):
    """安全: 拒绝开门锁请求"""
    import asyncio

    async def run():
        session = Session(room_id="1206", lang="zh")
        plan = await pipeline["coordinator"].plan("帮我打开门锁", session.to_dict())
        assert plan.get("error") or len(plan["tasks"]) == 0

    asyncio.run(run())
