import uuid
from contextlib import contextmanager
from contextvars import ContextVar
from src.telemetry.span import Span, SpanKind, SpanStatus

_current_trace: ContextVar = ContextVar("current_trace", default=None)


class Tracer:
    def __init__(self):
        self._traces: dict[str, Span] = {}
        self._completed: list[dict] = []

    def start_trace(self, room_id: str, lang: str) -> Span:
        trace_id = uuid.uuid4().hex[:24]
        root = Span(name="request", kind=SpanKind.AGENT, trace_id=trace_id,
                    attributes={"room_id": room_id, "lang": lang})
        self._traces[trace_id] = root
        _current_trace.set(root)
        return root

    def start_span(self, name: str, kind: SpanKind, parent: Span | None = None) -> Span:
        if parent is None:
            parent = _current_trace.get()
        trace_id = parent.trace_id if parent else uuid.uuid4().hex[:24]
        span = Span(name=name, kind=kind, trace_id=trace_id)
        if parent:
            parent.add_child(span)
        return span

    @contextmanager
    def span(self, name: str, kind: SpanKind):
        span = self.start_span(name, kind)
        try:
            yield span
        except Exception as e:
            span.add_event("exception", message=str(e))
            span.finish(SpanStatus.ERROR)
            raise
        else:
            span.finish(SpanStatus.OK)

    def finish_trace(self, trace_id: str | None = None):
        if trace_id is None:
            root = _current_trace.get()
        else:
            root = self._traces.get(trace_id)
        if root:
            root.finish()
            self._completed.append(root.to_dict())
            self._traces.pop(root.trace_id, None)
            _current_trace.set(None)

    def get_completed_traces(self, limit: int = 100) -> list[dict]:
        return self._completed[-limit:]

    @property
    def current_trace(self) -> Span | None:
        return _current_trace.get()
