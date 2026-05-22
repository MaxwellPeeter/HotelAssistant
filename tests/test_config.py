from src.config import Settings


def test_settings_defaults():
    import os
    for key in list(os.environ):
        if key.startswith("HA_"):
            del os.environ[key]
    s = Settings()
    assert s.llm_provider == "deepseek"
    assert s.llm_model == "deepseek-v4-pro"
    assert s.ws_port == 8765
    assert s.session_ttl_seconds == 86400
    assert s.log_level == "INFO"
    assert s.log_retention_days == 30
    assert s.llm_max_tokens == 4096
    assert s.llm_http_timeout == 120
    assert s.max_retries_per_task == 2
    assert s.max_tokens_per_request == 8000
    assert s.max_cost_per_request_usd == 0.05
    assert s.tool_loop_max_iterations == 5
    assert s.loop_window_size == 5


def test_settings_env_prefix():
    import os
    os.environ["HA_LLM_PROVIDER"] = "openai"
    os.environ["HA_WS_PORT"] = "9999"
    os.environ["HA_LOG_LEVEL"] = "DEBUG"
    s = Settings()
    assert s.llm_provider == "openai"
    assert s.ws_port == 9999
    assert s.log_level == "DEBUG"
    del os.environ["HA_LLM_PROVIDER"]
    del os.environ["HA_WS_PORT"]
    del os.environ["HA_LOG_LEVEL"]


def test_api_key_is_secret():
    import os
    os.environ["HA_LLM_API_KEY"] = "sk-test-123"
    s = Settings()
    assert s.llm_api_key.get_secret_value() == "sk-test-123"
    assert "sk-test-123" not in str(s)
    assert "sk-test-123" not in repr(s)
    del os.environ["HA_LLM_API_KEY"]


def test_api_key_defaults_empty():
    s = Settings()
    assert s.llm_api_key.get_secret_value() == ""


def test_log_path_default():
    s = Settings()
    assert s.log_path == "logs/hotel-assistant.log"
