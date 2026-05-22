import pytest
from src.session.store import Session, SessionStore


def test_session_creation():
    session = Session(room_id="1206", lang="zh")
    assert session.room_id == "1206"
    assert session.lang == "zh"
    assert session.last_skill == ""
    assert session.last_target == ""
    assert session.cart is None
    assert session.alarms == []


def test_session_serialization_roundtrip():
    session = Session(room_id="1206", lang="yue", last_skill="device", last_target="light")
    data = session.to_dict()
    restored = Session.from_dict(data)
    assert restored.room_id == session.room_id
    assert restored.lang == session.lang
    assert restored.last_skill == session.last_skill
    assert restored.last_target == session.last_target


def test_session_store_save_and_load(fake_redis):
    store = SessionStore(redis_client=fake_redis)
    session = Session(room_id="1206", lang="en")
    store.save(session)
    loaded = store.load("1206")
    assert loaded is not None
    assert loaded.room_id == "1206"
    assert loaded.lang == "en"


def test_session_store_load_missing(fake_redis):
    store = SessionStore(redis_client=fake_redis)
    result = store.load("nonexistent")
    assert result is None


def test_session_store_update_context(fake_redis):
    store = SessionStore(redis_client=fake_redis)
    session = Session(room_id="1206", lang="zh")
    store.save(session)
    store.update_context("1206", last_skill="ordering", last_target="chicken_rice")
    loaded = store.load("1206")
    assert loaded.last_skill == "ordering"
    assert loaded.last_target == "chicken_rice"


def test_session_ttl(fake_redis):
    store = SessionStore(redis_client=fake_redis, ttl_seconds=3600)
    session = Session(room_id="1206")
    store.save(session)
    ttl = fake_redis.ttl("session:1206")
    assert ttl > 0
