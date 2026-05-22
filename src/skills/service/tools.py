from src.skills.base import Tool
from src.skills.service.knowledge import SERVICE_TYPES, DELIVERY_ITEMS, REPAIR_TYPES


class CallServiceTool(Tool):
    name = "call_service"
    description = "Call hotel staff: " + ", ".join(SERVICE_TYPES.keys())
    is_readonly = False
    parameters = {
        "type": "object",
        "properties": {
            "type": {
                "enum": list(SERVICE_TYPES.keys())
            }
        },
        "required": ["type"],
    }

    async def execute(self, params):
        return {"success": True, "service": params.get("type", "unknown")}


class AddDeliveryItemTool(Tool):
    name = "add_delivery_item"
    description = "Add item for room delivery: " + ", ".join(DELIVERY_ITEMS.keys())
    is_readonly = False
    parameters = {
        "type": "object",
        "properties": {
            "item": {"enum": list(DELIVERY_ITEMS.keys())},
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
    description = "Report equipment fault: " + ", ".join(REPAIR_TYPES)
    is_readonly = False
    parameters = {
        "type": "object",
        "properties": {
            "type": {
                "enum": REPAIR_TYPES
            }
        },
        "required": ["type"],
    }

    async def execute(self, params):
        return {"success": True, "repair_type": params.get("type", "unknown")}
