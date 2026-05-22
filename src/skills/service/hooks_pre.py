from src.safety.validator import HookResult


def check_service_safety(task) -> HookResult:
    return HookResult(exit_code=0)
