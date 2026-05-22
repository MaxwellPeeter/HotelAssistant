from src.skills.base import Tool


class QueryFacilityTool(Tool):
    name = "query_facility"
    description = "Query hotel facility: pool, gym, restaurant, bar, kids_room, meeting_room, laundry, lounge, breakfast"
    is_readonly = True
    parameters = {"type": "object", "properties": {"facility": {"type": "string"}}, "required": ["facility"]}

    async def execute(self, params):
        return {"success": True, "facility": params["facility"]}


class QueryNearbyTool(Tool):
    name = "query_nearby"
    description = "Query nearby places: orchard_road, botanic_garden, marina_bay, sentosa, chinatown, clarke_quay, etc."
    is_readonly = True
    parameters = {"type": "object", "properties": {"place": {"type": "string"}}, "required": ["place"]}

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
