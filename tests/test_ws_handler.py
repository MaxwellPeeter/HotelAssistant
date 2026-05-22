import json
import pytest
from src.session.store import Session
from src.gateway.ws_handler import create_session_from_connect


def test_create_session_from_connect():
    session = create_session_from_connect("1206")
    assert session.room_id == "1206"
    assert session.lang == "zh"


def test_error_response_format():
    error = {
        "type": "error",
        "id": "msg-001",
        "reply": "抱歉，无法处理该请求",
        "reason": "safety_blocked",
        "commands": [],
    }
    assert error["type"] == "error"
    assert error["commands"] == []


def test_response_message_structure():
    response = {
        "type": "response",
        "id": "msg-001",
        "reply": "测试回复",
        "lang": "zh",
        "commands": [],
        "plan_id": "p-test",
        "elapsed_ms": 100,
    }
    assert response["type"] == "response"
    assert "reply" in response
    assert "commands" in response
    assert "plan_id" in response


async def test_session_persistence_roundtrip(fake_redis):
    from src.session.store import SessionStore
    store = SessionStore(redis_client=fake_redis)
    session = Session(room_id="1206", lang="zh")
    await store.save(session)
    session.add_history("user", "开灯")
    session.add_history("assistant", "已关灯")
    session.last_skill = "device"
    session.last_target = "light"
    await store.save(session)
    loaded = await store.load("1206")
    assert loaded.last_skill == "device"
    assert loaded.last_target == "light"
    assert len(loaded.history) == 2
