from src.skills.base import Tool
from src.skills.device.knowledge import DEVICE_CAPABILITIES, DEVICE_PARAM_SCHEMAS


def _build_set_device_schema():
    """Dynamically generate oneOf schema from DEVICE_CAPABILITIES + DEVICE_PARAM_SCHEMAS."""
    variants = []
    for device, caps in DEVICE_CAPABILITIES.items():
        action_param_schemas = []
        for action in caps["actions"]:
            param_schema = DEVICE_PARAM_SCHEMAS.get(device, {}).get(action, {})
            action_param_schemas.append({
                "properties": {
                    "action": {"const": action},
                    "params": {
                        "type": "object",
                        "properties": param_schema,
                        "additionalProperties": False,
                    } if param_schema else {"type": "object", "additionalProperties": False},
                },
                "required": ["action"],
            })
        variants.append({
            "properties": {
                "device": {"const": device},
            },
            "oneOf": action_param_schemas,
        })
    return {
        "type": "object",
        "properties": {
            "device": {"enum": list(DEVICE_CAPABILITIES.keys())},
        },
        "required": ["device", "action"],
        "oneOf": variants,
    }


class SetDeviceStateTool(Tool):
    name = "set_device_state"
    description = "Set a device's power state, brightness, temperature, speed, color, or position."
    is_readonly = False
    parameters = _build_set_device_schema()

    async def execute(self, params: dict) -> dict:
        return {
            "success": True,
            "device": params.get("device", "unknown"),
            "action": params.get("action", "unknown"),
            "params": params.get("params", {}),
        }


class GetDeviceStateTool(Tool):
    name = "get_device_state"
    description = "Get the current state of a device."
    is_readonly = True
    parameters = {"type": "object", "properties": {"device": {"type": "string"}}, "required": ["device"]}

    async def execute(self, params: dict) -> dict:
        return {"success": True, "device": params.get("device", "unknown"), "state": "unknown"}


class ActivateSceneTool(Tool):
    name = "activate_scene"
    description = "Activate a scene mode: night_mode, all_on, all_off, work_mode, relax_mode"
    is_readonly = False
    parameters = {"type": "object", "properties": {
        "scene": {"enum": ["night_mode", "all_on", "all_off", "work_mode", "relax_mode"]}
    }, "required": ["scene"]}

    async def execute(self, params: dict) -> dict:
        return {"success": True, "scene": params.get("scene", "unknown")}


class SetRoomModeTool(Tool):
    name = "set_room_mode"
    description = "Set room mode: do_not_disturb (on/off), cleaning (on/off)"
    is_readonly = False
    parameters = {"type": "object", "properties": {
        "mode": {"enum": ["do_not_disturb", "cleaning"]},
        "state": {"enum": ["on", "off"]},
    }, "required": ["mode", "state"]}

    async def execute(self, params: dict) -> dict:
        return {"success": True, "mode": params.get("mode", "unknown"), "state": params.get("state", "unknown")}
