from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    model_config = {"env_prefix": "HA_"}

    llm_provider: str = "anthropic"
    llm_model: str = "claude-sonnet-4-6"
    llm_api_key: str = ""
    llm_base_url: str = ""

    redis_url: str = "redis://localhost:6379/0"
    session_ttl_seconds: int = 86400

    ws_host: str = "0.0.0.0"
    ws_port: int = 8765

    max_retries_per_task: int = 2
    max_tokens_per_request: int = 8000
    max_cost_per_request_usd: float = 0.05


settings = Settings()
