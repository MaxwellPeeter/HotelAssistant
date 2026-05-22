from src.safety.rules import SAFETY_DENY_LIST, DEVICE_PARAM_BOUNDS
from src.safety.validator import SafetyValidator, HookResult


def test_validator_rejects_dangerous_operation():
    validator = SafetyValidator(SAFETY_DENY_LIST, DEVICE_PARAM_BOUNDS)
    result = validator.validate_safety("open_the_door", {"action": "unlock"})
    assert result.exit_code == 2


def test_validator_rejects_out_of_bounds_temperature():
    validator = SafetyValidator(SAFETY_DENY_LIST, DEVICE_PARAM_BOUNDS)
    result = validator.validate_device_params(device="ac", params={"temperature": 50})
    assert result.exit_code == 2
    assert "temperature" in result.message.lower()


def test_validator_accepts_valid_params():
    validator = SafetyValidator(SAFETY_DENY_LIST, DEVICE_PARAM_BOUNDS)
    result = validator.validate_device_params(device="ac", params={"temperature": 24})
    assert result.exit_code == 0


def test_validator_accepts_safe_action():
    validator = SafetyValidator(SAFETY_DENY_LIST, DEVICE_PARAM_BOUNDS)
    result = validator.validate_safety("set_temperature", {"temperature": 24})
    assert result.exit_code == 0


def test_validator_rejects_other_room():
    validator = SafetyValidator(SAFETY_DENY_LIST, DEVICE_PARAM_BOUNDS)
    result = validator.validate_safety("set_light", {"room": "整层楼"})
    assert result.exit_code == 2


def test_validator_accepts_boundary_temperature():
    validator = SafetyValidator(SAFETY_DENY_LIST, DEVICE_PARAM_BOUNDS)
    result = validator.validate_device_params(device="ac", params={"temperature": 10})
    assert result.exit_code == 0
