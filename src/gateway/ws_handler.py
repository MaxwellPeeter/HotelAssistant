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


def create_session_from_connect(room_id: str) -> Session:
    return Session(room_id=room_id, lang="zh")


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
        try:
            msg = json.loads(raw_message)
        except json.JSONDecodeError:
            await websocket.send(json.dumps({
                "type": "error", "id": "", "reply": "消息格式错误",
                "reason": "bad_json", "commands": [],
            }, ensure_ascii=False))
            continue

        msg_id = msg.get("id", "")
        user_text = msg.get("text", "")

        if room_id is None:
            room_id = msg.get("room_id", "unknown")
            session = await session_store.load(room_id)
            if session is None:
                session = create_session_from_connect(room_id)

        if not user_text.strip():
            await websocket.send(json.dumps({
                "type": "error", "id": msg_id, "reply": "我没听清，您想做什么？",
                "reason": "empty_input", "commands": [],
            }, ensure_ascii=False))
            continue

        t0 = time.time()
        telemetry = TelemetryCollector(tracer)
        tracer.start_trace(room_id, session.lang)

        plan = await coordinator.plan(user_text, session.to_dict())
        if plan.get("error"):
            await websocket.send(json.dumps({
                "type": "error", "id": msg_id, "reply": plan["error"],
                "reason": "plan_error", "commands": [],
            }, ensure_ascii=False))
            tracer.finish_trace()
            continue

        session.add_history("user", user_text)

        from src.skills.base import Task
        tasks = [Task(**t) for t in plan.get("tasks", [])]
        task_results = await dispatcher.dispatch(tasks, session.to_dict())

        verdict = verifier.verify(plan, task_results)

        elapsed_ms = int((time.time() - t0) * 1000)
        telemetry.record_final(verdict["verdict"], elapsed_ms)
        tracer.finish_trace()

        if verdict["verdict"] == "pass":
            response = verdict["final_response"]
            session.add_history("assistant", response["reply"])
            if tasks:
                session.last_skill = tasks[0].skill
                session.last_target = tasks[0].target
            await session_store.save(session)

            await websocket.send(json.dumps({
                "type": "response", "id": msg_id,
                "reply": response["reply"], "lang": session.lang,
                "commands": response["commands"],
                "plan_id": plan.get("plan_id", ""),
                "elapsed_ms": elapsed_ms,
            }, ensure_ascii=False))
        else:
            await websocket.send(json.dumps({
                "type": "error", "id": msg_id,
                "reply": "抱歉，无法处理该请求",
                "reason": "verification_failed",
                "commands": [],
            }, ensure_ascii=False))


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
