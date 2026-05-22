import json
import time
import asyncio
import websockets

from src.session.store import Session, SessionStore
from src.orchestrator.coordinator import Coordinator
from src.orchestrator.dispatch import Dispatcher
from src.orchestrator.verifier import Verifier
from src.telemetry.tracer import Tracer
from src.telemetry.collector import TelemetryCollector
from src.telemetry.span import SpanKind, SpanStatus
import logging
logger = logging.getLogger("hotel.ws_handler")

MAX_MESSAGE_SIZE = 1024 * 1024  # 1MB


def create_session_from_connect(room_id: str, lang: str = "zh") -> Session:
    return Session(room_id=room_id, lang=lang)


async def handle_connection(
    websocket,
    coordinator: Coordinator,
    dispatcher: Dispatcher,
    verifier: Verifier,
    session_store: SessionStore,
    tracer: Tracer,
):
    room_id = None
    session = None

    async for raw_message in websocket:
        if len(raw_message) > MAX_MESSAGE_SIZE:
            logger.warning("message too large: %d bytes", len(raw_message))
            continue
        try:
            msg = json.loads(raw_message)
        except json.JSONDecodeError:
            logger.error("req=%s | bad_json | raw=%s", "?", raw_message[:200])
            await websocket.send(json.dumps({
                "type": "error", "id": "", "reply": "消息格式错误",
                "reason": "bad_json", "commands": [],
            }, ensure_ascii=False))
            continue

        msg_id = msg.get("id", "")
        user_text = msg.get("text", "")

        if room_id is None:
            room_id = msg.get("room_id", "unknown")
            client_lang = msg.get("lang", "zh")
            session = await session_store.load(room_id)
            if session is None:
                session = create_session_from_connect(room_id, client_lang)

        logger.info("req=%s | room=%s | received text=%s", msg_id, room_id, user_text)

        if not user_text.strip():
            logger.warning("req=%s | empty_input", msg_id)
            await websocket.send(json.dumps({
                "type": "error", "id": msg_id, "reply": "我没听清，您想做什么？",
                "reason": "empty_input", "commands": [],
            }, ensure_ascii=False))
            continue

        t0 = time.time()
        root = tracer.start_trace(room_id, session.lang)
        try:
            # --- RETRIEVER: session load ---
            with tracer.span("session:state", SpanKind.RETRIEVER) as sess_span:
                sess_span.set_attribute("room_id", room_id)
                sess_span.set_attribute("history_count", len(session.history))

            # ==== Phase 1: Plan ====
            plan_start = time.time()
            with tracer.span("phase:plan", SpanKind.AGENT) as plan_span:
                plan_span.set_attribute("user_text", user_text)
                plan_span.add_event("normalize", text=coordinator._normalize(user_text))
                plan = await coordinator.plan(user_text, session.to_dict(), request_id=msg_id, tracer=tracer)
                plan_span.set_attribute("lang", plan.get("lang", ""))
                plan_span.set_attribute("task_count", len(plan.get("tasks", [])))

                # GATE_P
                with tracer.span("gate:plan", SpanKind.GUARDRAIL) as gate_p:
                    has_error = bool(plan.get("error"))
                    gate_p.set_attribute("exit_code", 2 if has_error else 0)
                    gate_p.set_attribute("status", "blocked" if has_error else "passed")
            plan_span.set_attribute("latency_ms", int((time.time() - plan_start) * 1000))
            plan_ms = int((time.time() - plan_start) * 1000)

            if plan.get("error"):
                logger.warning("req=%s | plan_error | reason=%s", msg_id, plan["error"])
                await websocket.send(json.dumps({
                    "type": "error", "id": msg_id, "reply": plan["error"],
                    "reason": "plan_error", "commands": [],
                }, ensure_ascii=False))
                continue

            session.add_history("user", user_text)

            # ==== Phase 2: Execute ====
            exec_start = time.time()
            from src.skills.base import Task
            tasks = [Task(**t) for t in plan.get("tasks", [])]

            task_results = []
            with tracer.span("phase:execute", SpanKind.AGENT) as exec_span:
                exec_span.set_attribute("task_count", len(tasks))

                # Dispatch inside exec span -- creates its own task/hook spans
                task_results = await dispatcher.dispatch(tasks, session.to_dict(), request_id=msg_id, tracer=tracer)

                # Post-exec evaluator spans per task
                for i, tr in enumerate(task_results):
                    if i < len(tasks):
                        task_name = f"task:{tasks[i].skill}"
                    else:
                        task_name = "task:unknown"
                    with tracer.span("eval:" + tasks[i].skill if i < len(tasks) else "eval:unknown", SpanKind.EVALUATOR) as eval_span:
                        eval_span.set_attribute("status", tr.status)
                        eval_span.set_attribute("intent", tasks[i].intent if i < len(tasks) else "")
                        if tr.output:
                            eval_span.set_attribute("command_count", len(tr.output.get("commands", [])))
            exec_span.set_attribute("latency_ms", int((time.time() - exec_start) * 1000))
            exec_ms = int((time.time() - exec_start) * 1000)

            # ==== Phase 3: Verify ====
            verify_start = time.time()
            with tracer.span("phase:verify", SpanKind.AGENT) as verify_span:
                verdict = verifier.verify(plan, task_results, request_id=msg_id)
                verify_span.set_attribute("verdict", verdict["verdict"])
                verify_span.set_attribute("issue_count", len(verdict.get("issues", [])))

                with tracer.span("gate:verify", SpanKind.GUARDRAIL) as gate_v:
                    gate_v.set_attribute("exit_code", 0 if verdict["verdict"] == "pass" else 2)
                    gate_v.set_attribute("status", "passed" if verdict["verdict"] == "pass" else "blocked")
            verify_span.set_attribute("latency_ms", int((time.time() - verify_start) * 1000))
            verify_ms = int((time.time() - verify_start) * 1000)

            elapsed_ms = int((time.time() - t0) * 1000)
            root.set_attribute("plan_ms", plan_ms)
            root.set_attribute("exec_ms", exec_ms)
            root.set_attribute("verify_ms", verify_ms)
            root.set_attribute("total_latency_ms", elapsed_ms)

            if verdict["verdict"] == "pass":
                response = verdict["final_response"]
                logger.info("req=%s | reply=%s | commands=%s | verdict=pass | total_ms=%d",
                            msg_id, response["reply"],
                            json.dumps(response["commands"], ensure_ascii=False),
                            elapsed_ms)
                session.add_history("assistant", response["reply"])
                if tasks:
                    session.last_skill = tasks[0].skill
                    session.last_target = tasks[0].target
                # Update ordering state if skill modified it
                for tr in task_results:
                    if tr.output and "ordering_state" in tr.output:
                        session.ordering_state = tr.output["ordering_state"]
                await session_store.save(session)

                await websocket.send(json.dumps({
                    "type": "response", "id": msg_id,
                    "reply": response["reply"], "lang": session.lang,
                    "commands": response["commands"],
                    "plan_id": plan.get("plan_id", ""),
                    "elapsed_ms": elapsed_ms,
                }, ensure_ascii=False))
            else:
                logger.error("req=%s | verification_failed | total_ms=%d", msg_id, elapsed_ms)
                await websocket.send(json.dumps({
                    "type": "error", "id": msg_id,
                    "reply": "抱歉，无法处理该请求",
                    "reason": "verification_failed",
                    "commands": [],
                }, ensure_ascii=False))
        finally:
            tracer.finish_trace()
            await _send_trace(websocket, msg_id, tracer)


async def _send_trace(websocket, msg_id: str, tracer: Tracer):
    """发送最近完成的 trace 给客户端"""
    traces = tracer.get_completed_traces(limit=1)
    if traces:
        trace = traces[-1]
        trace_body = json.dumps(trace, ensure_ascii=False, default=str)
        logger.debug("req=%s | trace_sent | %s", msg_id, trace_body)
        await websocket.send(json.dumps({
            "type": "trace",
            "id": msg_id,
            "trace": trace,
        }, ensure_ascii=False, default=str))


async def start_server(
    host: str, port: int,
    coordinator: Coordinator,
    dispatcher: Dispatcher,
    verifier: Verifier,
    session_store: SessionStore,
):
    tracer = Tracer()

    async def on_connect(websocket):
        await handle_connection(websocket, coordinator, dispatcher, verifier, session_store, tracer)

    async with websockets.serve(on_connect, host, port):
        await asyncio.Future()
