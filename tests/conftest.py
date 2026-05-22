import pytest
from fakeredis.aioredis import FakeRedis

from src.config import Settings


@pytest.fixture
def test_settings():
    return Settings(
        llm_provider="test",
        llm_model="test-model",
        llm_api_key="test-key",
        redis_url="fake://localhost",
        ws_port=0,
    )


@pytest.fixture
def fake_redis():
    return FakeRedis()


@pytest.fixture
def sample_session_data():
    return {
        "room_id": "1206",
        "lang": "zh",
        "last_skill": "device",
        "last_target": "light",
        "cart": None,
        "alarms": [],
    }
