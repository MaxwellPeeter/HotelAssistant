from src.skills.base import Tool
from src.skills.ordering.knowledge import MENU_EXPRESS, MENU_BEVERAGE, BREAKFAST_SETS

ALL_ITEMS = list(MENU_EXPRESS.keys()) + list(MENU_BEVERAGE.keys())


class BrowseMenuTool(Tool):
    name = "browse_menu"
    description = "Browse menus: express (12 dishes), beverages (12 drinks), breakfast_sets (3 sets)"
    is_readonly = True
    parameters = {"type": "object", "properties": {"menu": {"type": "string", "default": "express"}}}

    async def execute(self, params):
        return {"success": True, "menu": params.get("menu", "express")}


class AddToCartTool(Tool):
    name = "add_to_cart"
    description = "Add item to cart: " + ", ".join(ALL_ITEMS)
    is_readonly = False
    parameters = {
        "type": "object",
        "properties": {
            "item": {"enum": ALL_ITEMS},
            "quantity": {"type": "integer", "default": 1},
        },
        "required": ["item"],
    }

    async def execute(self, params):
        return {"success": True, "item": params.get("item", ""), "quantity": params.get("quantity", 1)}


class RemoveFromCartTool(Tool):
    name = "remove_from_cart"
    description = "Remove item from cart or cancel all"
    is_readonly = False
    parameters = {"type": "object", "properties": {"item": {"type": "string"}}}

    async def execute(self, params):
        return {"success": True, "removed": params.get("item", "all")}


class ViewCartTool(Tool):
    name = "view_cart"
    description = "View current cart items and total"
    is_readonly = True
    parameters = {"type": "object", "properties": {}}

    async def execute(self, params):
        return {"success": True, "cart": {"items": [], "total": 0}}


class ModifyQuantityTool(Tool):
    name = "modify_quantity"
    description = "Change quantity of an item in cart"
    is_readonly = False
    parameters = {"type": "object", "properties": {"item": {"type": "string"}, "quantity": {"type": "integer"}}, "required": ["item", "quantity"]}

    async def execute(self, params):
        return {"success": True, "item": params.get("item", ""), "quantity": params.get("quantity", 0)}


class AddNoteTool(Tool):
    name = "add_note"
    description = "Add note to last item: less salt, no cilantro, extra spicy, ice, no ice, etc."
    is_readonly = False
    parameters = {"type": "object", "properties": {"note": {"type": "string"}}, "required": ["note"]}

    async def execute(self, params):
        return {"success": True, "note": params.get("note", "")}


class ConfirmOrderTool(Tool):
    name = "confirm_order"
    description = "Confirm and submit order"
    is_readonly = False
    parameters = {"type": "object", "properties": {}}

    async def execute(self, params):
        return {"success": True, "order_id": "ord-001"}


class CancelOrderTool(Tool):
    name = "cancel_order"
    description = "Cancel entire order, clear cart"
    is_readonly = False
    parameters = {"type": "object", "properties": {}}

    async def execute(self, params):
        return {"success": True}


class ConfigureMealSetTool(Tool):
    name = "configure_meal_set"
    description = "Configure breakfast set: " + ", ".join(BREAKFAST_SETS.keys())
    is_readonly = False
    parameters = {
        "type": "object",
        "properties": {
            "set_type": {"enum": list(BREAKFAST_SETS.keys())},
            "choices": {"type": "object"},
        },
        "required": ["set_type"],
    }

    async def execute(self, params):
        return {"success": True, "set": params.get("set_type", ""), "choices": params.get("choices", {})}
