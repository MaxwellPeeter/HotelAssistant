import asyncio
import redis.asyncio as aioredis

from src.config import settings
from src.llm.client import LLMClient
from src.llm.adapters.deepseek import DeepSeekAdapter
from src.skills.registry import SkillRegistry
from src.skills.device.skill import DeviceSkill
from src.skills.service.skill import ServiceSkill
from src.skills.info.skill import InfoSkill
from src.skills.chitchat.skill import ChitchatSkill
from src.skills.ordering.skill import OrderingSkill
from src.orchestrator.coordinator import Coordinator
from src.orchestrator.dispatch import Dispatcher
from src.orchestrator.verifier import Verifier
from src.safety.validator import SafetyValidator
from src.safety.rules import SAFETY_DENY_LIST, DEVICE_PARAM_BOUNDS
from src.session.store import SessionStore
from src.gateway.ws_handler import start_server
from src.logging_setup import setup_logging


async def main():
    logger = setup_logging(
        level_name=settings.log_level,
        log_path=settings.log_path,
        retention_days=settings.log_retention_days,
    )
    logger.info("log_level=%s | host=%s | port=%s | provider=%s | model=%s",
                settings.log_level, settings.ws_host, settings.ws_port,
                settings.llm_provider, settings.llm_model)
    adapter = DeepSeekAdapter(
        model=settings.llm_model,
        api_key=settings.llm_api_key.get_secret_value(),
        base_url=settings.llm_base_url,
    )
    llm_client = LLMClient(adapter=adapter)
    redis_client = aioredis.from_url(settings.redis_url)

    # 启动前检查 Redis 连通性
    try:
        await redis_client.ping()
        logger.info("redis_connected | url=%s", settings.redis_url)
        print(f"Redis connected: {settings.redis_url}")
    except Exception as e:
        logger.error("redis_unavailable | url=%s | error=%s", settings.redis_url, e)
        print(f"FATAL: Redis unavailable at {settings.redis_url}")
        print(f"  Error: {e}")
        print(f"  Start Redis first, e.g.: redis-server --daemonize yes")
        raise SystemExit(1)
    session_store = SessionStore(redis_client, ttl_seconds=settings.session_ttl_seconds)

    registry = SkillRegistry()
    registry.register(DeviceSkill(llm_client=llm_client))
    registry.register(ServiceSkill(llm_client=llm_client))
    registry.register(InfoSkill(llm_client=llm_client))
    registry.register(ChitchatSkill(llm_client=llm_client))
    registry.register(OrderingSkill(llm_client=llm_client))
    logger.info("skills_registered | count=%d | skills=%s", len(registry.list_all()), registry.list_all())

    safety = SafetyValidator(SAFETY_DENY_LIST, DEVICE_PARAM_BOUNDS)
    coordinator = Coordinator(llm_client=llm_client, skill_registry=registry)
    dispatcher = Dispatcher(skill_registry=registry, safety_validator=safety, max_retries=settings.max_retries_per_task)
    verifier = Verifier(safety_validator=safety)

    logger.info("server_ready | ws=ws://%s:%s", settings.ws_host, settings.ws_port)
    print(f"Starting Hotel Assistant on {settings.ws_host}:{settings.ws_port}")
    await start_server(
        host=settings.ws_host, port=settings.ws_port,
        coordinator=coordinator, dispatcher=dispatcher,
        verifier=verifier, session_store=session_store,
    )


if __name__ == "__main__":
    asyncio.run(main())
