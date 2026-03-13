import asyncio
import json

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.services.test_run_service import get_event_queue
from app.services.screen_stream_service import stream_device_screen

router = APIRouter()


@router.websocket("/ws/test-runs/{run_id}")
async def test_run_ws(websocket: WebSocket, run_id: str):
    """WebSocket endpoint for streaming live test execution events."""
    await websocket.accept()
    queue = get_event_queue(run_id)

    try:
        while True:
            try:
                event = await asyncio.wait_for(queue.get(), timeout=30.0)
                await websocket.send_text(json.dumps(event, default=str))

                if event.get("type") in ("run_completed", "error"):
                    break
            except asyncio.TimeoutError:
                # Send keepalive ping
                await websocket.send_text(json.dumps({"type": "ping"}))
    except WebSocketDisconnect:
        pass


@router.websocket("/ws/device-screen/{serial}")
async def device_screen_ws(websocket: WebSocket, serial: str):
    """WebSocket endpoint for streaming live device screenshots."""
    await websocket.accept()

    async def send_fn(data: dict):
        await websocket.send_text(json.dumps(data, default=str))

    async def receive_fn() -> dict:
        text = await websocket.receive_text()
        return json.loads(text)

    try:
        await stream_device_screen(serial, send_fn, receive_fn)
    except WebSocketDisconnect:
        pass
    except Exception:
        pass


# Chat event queues (session_id -> asyncio.Queue)
_chat_event_queues: dict[str, asyncio.Queue] = {}


def get_chat_event_queue(session_id: str) -> asyncio.Queue:
    if session_id not in _chat_event_queues:
        _chat_event_queues[session_id] = asyncio.Queue()
    return _chat_event_queues[session_id]


def remove_chat_event_queue(session_id: str):
    _chat_event_queues.pop(session_id, None)


@router.websocket("/ws/chat/{session_id}")
async def chat_ws(websocket: WebSocket, session_id: str):
    """WebSocket endpoint for streaming chat execution events."""
    await websocket.accept()
    queue = get_chat_event_queue(session_id)

    try:
        while True:
            try:
                event = await asyncio.wait_for(queue.get(), timeout=30.0)
                await websocket.send_text(json.dumps(event, default=str))

                if event.get("type") in ("execution_completed", "execution_error"):
                    break
            except asyncio.TimeoutError:
                await websocket.send_text(json.dumps({"type": "ping"}))
    except WebSocketDisconnect:
        pass
