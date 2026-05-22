from pydantic import SecretStr
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    model_config = {"env_prefix": "HA_", "env_file": ".env"}

    # --- Logging ---
    log_level: str = "DEBUG"
    log_path: str = "logs/hotel-assistant.log"
    log_retention_days: int = 30

    # --- LLM ---
    llm_provider: str = "deepseek"
    llm_model: str = "deepseek-v4-pro"
    llm_api_key: SecretStr = SecretStr("")
    llm_base_url: str = ""
    llm_max_tokens: int = 4096
    llm_http_timeout: int = 120
    llm_reasoning: bool = False

    # --- Redis ---
    redis_url: str = "redis://localhost:6379/0"

    # --- Session ---
    session_ttl_seconds: int = 86400

    # --- WebSocket ---
    ws_host: str = "0.0.0.0"
    ws_port: int = 8765

    # --- Retry ---
    max_retries_per_task: int = 2

    # --- Guardrail ---
    max_tokens_per_request: int = 8000
    max_cost_per_request_usd: float = 0.05
    tool_loop_max_iterations: int = 5
    loop_window_size: int = 5


settings = Settings()
