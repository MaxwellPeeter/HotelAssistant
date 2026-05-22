import time
import uuid
from dataclasses import dataclass, field
from enum import Enum


class SpanKind(str, Enum):
    AGENT = "agent"
    LLM = "llm"
    TOOL = "tool"
    RETRIEVER = "retriever"
    GUARDRAIL = "guardrail"
    EVALUATOR = "evaluator"


class SpanStatus(str, Enum):
    OK = "ok"
    ERROR = "error"


@dataclass
class Span:
    name: str
    kind: SpanKind
    trace_id: str
    parent_id: str = ""
    span_id: str = field(default_factory=lambda: uuid.uuid4().hex[:16])
    start_time: float = field(default_factory=time.time)
    end_time: float = 0.0
    status: SpanStatus = SpanStatus.OK
    attributes: dict = field(default_factory=dict)
    events: list[dict] = field(default_factory=list)
    children: list["Span"] = field(default_factory=list)

    @property
    def latency_ms(self) -> float:
        if self.end_time:
            return (self.end_time - self.start_time) * 1000
        return 0.0

    def add_event(self, name: str, **attrs):
        self.events.append({"name": name, "timestamp": time.time(), "attributes": attrs})

    def set_attribute(self, key: str, value):
        self.attributes[key] = value

    def add_child(self, child: "Span"):
        child.parent_id = self.span_id
        self.children.append(child)

    def finish(self, status: SpanStatus = SpanStatus.OK):
        self.end_time = time.time()
        self.status = status

    def to_dict(self) -> dict:
        return {
            "name": self.name, "kind": self.kind.value, "trace_id": self.trace_id,
            "parent_id": self.parent_id, "span_id": self.span_id,
            "start_time": self.start_time, "end_time": self.end_time,
            "latency_ms": self.latency_ms, "status": self.status.value,
            "attributes": self.attributes, "events": self.events,
            "children": [c.to_dict() for c in self.children],
        }
