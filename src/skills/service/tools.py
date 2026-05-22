from src.skills.base import Tool


class CallServiceTool(Tool):
    name = "call_service"
    description = "Call hotel staff: front_desk, housekeeping, concierge, maintenance, manager, laundry"
    is_readonly = False
    parameters = {
        "type": "object",
        "properties": {
            "type": {
                "enum": [
                    "front_desk", "housekeeping", "concierge",
                    "maintenance", "manager", "laundry",
                ]
            }
        },
        "required": ["type"],
    }

    async def execute(self, params):
        return {"success": True, "service": params.get("type", "unknown")}


class AddDeliveryItemTool(Tool):
    name = "add_delivery_item"
    description = "Add item for room delivery: water, towel, toiletries, toothbrush, toothpaste, slippers"
    is_readonly = False
    parameters = {
        "type": "object",
        "properties": {
            "item": {"type": "string"},
            "quantity": {"type": "integer", "default": 1},
        },
        "required": ["item"],
    }

    async def execute(self, params):
        return {"success": True, "item": params.get("item", ""), "quantity": params.get("quantity", 1)}


class SetAlarmTool(Tool):
    name = "set_alarm"
    description = "Set a wake-up alarm. time: HH:MM, date: YYYY-MM-DD or 'tomorrow'. Max 24 hours from now."
    is_readonly = False
    parameters = {
        "type": "object",
        "properties": {
            "time": {"type": "string"},
            "date": {"type": "string"},
        },
        "required": ["time", "date"],
    }

    async def execute(self, params):
        return {"success": True, "alarm": params}


class QueryAlarmTool(Tool):
    name = "query_alarm"
    description = "Query current active alarms"
    is_readonly = True
    parameters = {"type": "object", "properties": {}}

    async def execute(self, params):
        return {"success": True, "alarms": []}


class CancelAlarmTool(Tool):
    name = "cancel_alarm"
    description = "Cancel alarm(s)"
    is_readonly = False
    parameters = {"type": "object", "properties": {}}

    async def execute(self, params):
        return {"success": True, "message": "Alarms cancelled"}


class ReportRepairTool(Tool):
    name = "report_repair"
    description = (
        "Report equipment fault: network, bathroom, tv, toilet, phone, "
        "heating_pad, faucet, desk, bathtub, ac, lighting, other"
    )
    is_readonly = False
    parameters = {
        "type": "object",
        "properties": {
            "type": {
                "enum": [
                    "network", "bathroom", "tv", "toilet", "phone",
                    "heating_pad", "faucet", "desk", "bathtub",
                    "ac", "lighting", "other",
                ]
            }
        },
        "required": ["type"],
    }

    async def execute(self, params):
        return {"success": True, "repair_type": params.get("type", "unknown")}
