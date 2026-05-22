from src.safety.validator import HookResult
from src.safety.rules import SAFETY_DENY_LIST, DEVICE_PARAM_BOUNDS
from src.safety.validator import SafetyValidator

_validator = SafetyValidator(SAFETY_DENY_LIST, DEVICE_PARAM_BOUNDS)


def validate_device_params(task) -> HookResult:
    params = task.params
    device = task.target
    if device in DEVICE_PARAM_BOUNDS and DEVICE_PARAM_BOUNDS[device]:
        return _validator.validate_device_params(device, params)
    return HookResult(exit_code=0)


def check_safety_bounds(task) -> HookResult:
    return _validator.validate_safety(task.intent, task.params)
