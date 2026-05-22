from src.telemetry.circuit_breaker import CircuitBreaker, BreakerStatus


def test_ok():
    cb = CircuitBreaker(max_tokens=1000, max_llm_calls=10)
    assert cb.check(total_tokens=500, llm_calls=3) == BreakerStatus.OK


def test_tripped_tokens():
    cb = CircuitBreaker(max_tokens=1000)
    assert cb.check(total_tokens=1500) == BreakerStatus.TRIPPED


def test_warning_at_80pct():
    cb = CircuitBreaker(max_tokens=1000)
    assert cb.check(total_tokens=850) == BreakerStatus.WARNING


def test_tripped_cost():
    cb = CircuitBreaker(max_cost_usd=0.02)
    assert cb.check(cost=0.03) == BreakerStatus.TRIPPED


def test_tripped_llm_calls():
    cb = CircuitBreaker(max_llm_calls=5)
    assert cb.check(llm_calls=6) == BreakerStatus.TRIPPED


def test_tripped_tool_calls():
    cb = CircuitBreaker(max_tool_calls=10)
    assert cb.check(tool_calls=11) == BreakerStatus.TRIPPED
