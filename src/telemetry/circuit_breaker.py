import logging
from enum import Enum

from src.config import settings

logger = logging.getLogger("hotel.circuit_breaker")


class BreakerStatus(str, Enum):
    OK = "ok"
    WARNING = "warning"
    TRIPPED = "tripped"


class CircuitBreaker:
    def __init__(self, max_tokens=None, max_llm_calls=None,
                 max_tool_calls=None, max_cost_usd=None):
        self.max_tokens = max_tokens if max_tokens is not None else settings.max_tokens_per_request
        self.max_llm_calls = max_llm_calls if max_llm_calls is not None else 10
        self.max_tool_calls = max_tool_calls if max_tool_calls is not None else 15
        self.max_cost_usd = max_cost_usd if max_cost_usd is not None else settings.max_cost_per_request_usd

    def check(self, total_tokens: int = 0, llm_calls: int = 0,
              tool_calls: int = 0, cost: float = 0.0) -> BreakerStatus:
        if total_tokens > self.max_tokens:
            logger.warning("circuit_tripped | reason=token_budget_exceeded | tokens=%d | limit=%d",
                          total_tokens, self.max_tokens)
            return BreakerStatus.TRIPPED
        if llm_calls > self.max_llm_calls:
            logger.warning("circuit_tripped | reason=llm_call_limit_exceeded | calls=%d | limit=%d",
                          llm_calls, self.max_llm_calls)
            return BreakerStatus.TRIPPED
        if tool_calls > self.max_tool_calls:
            logger.warning("circuit_tripped | reason=tool_call_limit_exceeded | calls=%d | limit=%d",
                          tool_calls, self.max_tool_calls)
            return BreakerStatus.TRIPPED
        if cost > self.max_cost_usd:
            logger.warning("circuit_tripped | reason=cost_limit_exceeded | cost=%.4f | limit=%.4f",
                          cost, self.max_cost_usd)
            return BreakerStatus.TRIPPED

        if (total_tokens > self.max_tokens * 0.8
            or llm_calls > self.max_llm_calls * 0.8
            or tool_calls > self.max_tool_calls * 0.8
            or cost > self.max_cost_usd * 0.8):
            return BreakerStatus.WARNING

        return BreakerStatus.OK
