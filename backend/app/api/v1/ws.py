import asyncio
import json

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.services.test_run_service import get_event_queue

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
