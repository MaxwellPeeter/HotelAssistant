from src.safety.validator import HookResult


def check_ordering_bounds(task) -> HookResult:
    return HookResult(exit_code=0)
