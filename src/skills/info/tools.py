from src.skills.base import Tool
from src.skills.info.knowledge import HOTEL_FACILITIES, NEARBY_PLACES


class QueryFacilityTool(Tool):
    name = "query_facility"
    description = "Query hotel facility: " + ", ".join(HOTEL_FACILITIES.keys())
    is_readonly = True
    parameters = {
        "type": "object",
        "properties": {"facility": {"enum": list(HOTEL_FACILITIES.keys())}},
        "required": ["facility"],
    }

    async def execute(self, params):
        return {"success": True, "facility": params["facility"]}


class QueryNearbyTool(Tool):
    name = "query_nearby"
    description = "Query nearby places: " + ", ".join(NEARBY_PLACES.keys())
    is_readonly = True
    parameters = {
        "type": "object",
        "properties": {"place": {"enum": list(NEARBY_PLACES.keys())}},
        "required": ["place"],
    }

    async def execute(self, params):
        return {"success": True, "place": params["place"]}


class QueryWeatherTool(Tool):
    name = "query_weather"
    description = "Query weather for a city/date. Default: Singapore, today."
    is_readonly = True
    parameters = {"type": "object", "properties": {"city": {"type": "string"}, "date": {"type": "string"}}}

    async def execute(self, params):
        return {"success": True, "city": params.get("city", "Singapore"), "weather": "mock"}


class QueryTimeTool(Tool):
    name = "query_time"
    description = "Query current time or calculate time differences"
    is_readonly = True
    parameters = {"type": "object", "properties": {"city": {"type": "string"}}}

    async def execute(self, params):
        return {"success": True, "city": params.get("city", "Singapore")}
