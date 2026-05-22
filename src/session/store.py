import asyncio
import json
import logging
from dataclasses import dataclass, field
from typing import Optional

from src.config import settings

logger = logging.getLogger("hotel.session")


@dataclass
class OrderItem:
    name: str
    quantity: int = 1
    notes: str = ""


@dataclass
class Cart:
    items: list[OrderItem] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "items": [{"name": i.name, "quantity": i.quantity, "notes": i.notes} for i in self.items]
        }

    @classmethod
    def from_dict(cls, data: dict | None) -> Optional["Cart"]:
        if data is None:
            return None
        cart = cls()
        for item in data.get("items", []):
            cart.items.append(OrderItem(**item))
        return cart


@dataclass
class Alarm:
    time: str      # "HH:MM"
    date: str      # "YYYY-MM-DD"
    label: str = ""

    def to_dict(self) -> dict:
        return {"time": self.time, "date": self.date, "label": self.label}

    @classmethod
    def from_dict(cls, data: dict) -> "Alarm":
        return cls(**data)


@dataclass
class Session:
    room_id: str
    lang: str = "zh"
    history: list[dict] = field(default_factory=list)
    last_skill: str = ""
    last_target: str = ""
    cart: Cart | None = None
    alarms: list[Alarm] = field(default_factory=list)
    ordering_state: dict | None = None

    MAX_HISTORY = 20

    def add_history(self, role: str, content: str):
        self.history.append({"role": role, "content": content})
        if len(self.history) > self.MAX_HISTORY:
            self.history = self.history[-self.MAX_HISTORY:]

    def to_dict(self) -> dict:
        return {
            "room_id": self.room_id,
            "lang": self.lang,
            "history": self.history,
            "last_skill": self.last_skill,
            "last_target": self.last_target,
            "cart": self.cart.to_dict() if self.cart else None,
            "alarms": [a.to_dict() for a in self.alarms],
            "ordering_state": self.ordering_state,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Session":
        session = cls(
            room_id=data["room_id"],
            lang=data.get("lang", "zh"),
            last_skill=data.get("last_skill", ""),
            last_target=data.get("last_target", ""),
        )
        session.history = data.get("history", [])
        session.cart = Cart.from_dict(data.get("cart"))
        session.alarms = [Alarm.from_dict(a) for a in data.get("alarms", [])]
        session.ordering_state = data.get("ordering_state")
        return session


class SessionStore:
    def __init__(self, redis_client, ttl_seconds: int = None):
        if ttl_seconds is None:
            ttl_seconds = settings.session_ttl_seconds
        self._redis = redis_client
        self._ttl = ttl_seconds

    def _key(self, room_id: str) -> str:
        return f"session:{room_id}"

    async def save(self, session: Session):
        try:
            await self._redis.setex(
                self._key(session.room_id),
                self._ttl,
                json.dumps(session.to_dict(), ensure_ascii=False),
            )
            logger.debug("save | room_id=%s | history_count=%d | ttl=%ds | data=%s",
                         session.room_id, len(session.history), self._ttl,
                         json.dumps(session.to_dict(), ensure_ascii=False))
        except Exception as e:
            logger.error("operation_failed | action=save | room_id=%s | error=%s",
                         session.room_id, e)
            raise

    async def load(self, room_id: str) -> Session | None:
        try:
            data = await self._redis.get(self._key(room_id))
        except Exception as e:
            logger.error("operation_failed | action=load | room_id=%s | error=%s", room_id, e)
            raise
        found = data is not None
        if data:
            session_data = json.loads(data)
            logger.debug("load | room_id=%s | found=true | data=%s",
                         room_id, data if isinstance(data, str) else data.decode())
        else:
            logger.debug("load | room_id=%s | found=false", room_id)
        if data is None:
            return None
        return Session.from_dict(json.loads(data))

    async def update_context(self, room_id: str, **kwargs):
        """Atomically update session fields with optimistic retry."""
        for attempt in range(5):
            session = await self.load(room_id)
            if session is None:
                return
            for key, value in kwargs.items():
                if hasattr(session, key):
                    setattr(session, key, value)
            try:
                await self.save(session)
                return
            except Exception:
                if attempt == 4:
                    raise
                await asyncio.sleep(0.02 * (attempt + 1))

    async def delete(self, room_id: str):
        await self._redis.delete(self._key(room_id))
