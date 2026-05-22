import json
import re
from dataclasses import dataclass


@dataclass
class HookResult:
    exit_code: int  # 0=pass, 1=warn, 2=block
    message: str = ""
    fix_hint: str = ""


class SafetyValidator:
    def __init__(
        self,
        deny_list: list[tuple[str, str]],
        device_bounds: dict[str, dict[str, tuple]] | None = None,
    ):
        self._deny_list = deny_list
        self._device_bounds = device_bounds or {}

    def validate_safety(self, action: str, params: dict) -> HookResult:
        """全局安全检查"""
        text = json.dumps(params, ensure_ascii=False) + " " + action
        for pattern, reason in self._deny_list:
            if re.search(pattern, text, re.IGNORECASE):
                return HookResult(exit_code=2, message=reason)
        return HookResult(exit_code=0)

    def validate_device_params(self, device: str, params: dict) -> HookResult:
        """设备参数边界校验"""
        bounds = self._device_bounds.get(device, {})
        for param_name, (lo, hi) in bounds.items():
            if param_name in params:
                val = params[param_name]
                if not (lo <= val <= hi):
                    return HookResult(
                        exit_code=2,
                        message=f"参数 {param_name}={val} 超出范围 [{lo}, {hi}]",
                        fix_hint=f"请将 {param_name} 设置在 {lo} 到 {hi} 之间",
                    )
        return HookResult(exit_code=0)
