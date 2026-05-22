from src.config import Settings


def test_settings_defaults():
    s = Settings()
    assert s.llm_provider == "anthropic"
    assert s.ws_port == 8765
    assert s.session_ttl_seconds == 86400


def test_settings_env_prefix():
    import os
    os.environ["HA_LLM_PROVIDER"] = "openai"
    s = Settings()
    assert s.llm_provider == "openai"
    del os.environ["HA_LLM_PROVIDER"]


def test_test_settings_fixture(test_settings):
    assert test_settings.llm_provider == "test"
    assert test_settings.ws_port == 0
