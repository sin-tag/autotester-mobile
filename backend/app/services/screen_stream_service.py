"""Service for streaming device screenshots via WebSocket."""

import asyncio
import base64
import os
import time

from app.config import settings
from app.core.device.android_controller import AndroidController


async def stream_device_screen(
    serial: str,
    send_fn,
    receive_fn,
    interval_ms: int = 1000,
):
    """Stream screenshots from a device to a WebSocket client.

    Args:
        serial: ADB device serial
        send_fn: async function to send JSON to client
        receive_fn: async function to receive JSON from client (for interval changes)
        interval_ms: initial interval between frames in milliseconds
    """
    controller = AndroidController(serial, adb_path=settings.ADB_PATH)
    screenshot_dir = os.path.join(settings.SCREENSHOT_STORAGE_DIR, "stream")
    os.makedirs(screenshot_dir, exist_ok=True)

    current_interval = interval_ms / 1000.0  # Convert to seconds

    async def handle_client_messages():
        nonlocal current_interval
        try:
            while True:
                msg = await receive_fn()
                if msg.get("type") == "set_interval":
                    ms = max(200, min(5000, msg.get("interval_ms", 1000)))
                    current_interval = ms / 1000.0
        except Exception:
            pass

    # Start listening for client messages in background
    listener_task = asyncio.create_task(handle_client_messages())

    try:
        while True:
            try:
                # Capture screenshot
                save_path = os.path.join(screenshot_dir, f"{serial}_{int(time.time() * 1000)}.png")
                result = await controller.get_screenshot(save_path)

                if result:
                    # Read and encode to base64
                    with open(result, "rb") as f:
                        img_data = base64.b64encode(f.read()).decode("utf-8")

                    suffix = "jpeg" if result.endswith((".jpg", ".jpeg")) else "png"
                    await send_fn({
                        "type": "frame",
                        "data": f"data:image/{suffix};base64,{img_data}",
                        "timestamp": int(time.time() * 1000),
                    })

                    # Cleanup temp file
                    try:
                        os.remove(result)
                    except OSError:
                        pass

            except Exception:
                # Send error frame but keep trying
                await send_fn({"type": "error", "message": "Failed to capture screenshot"})

            await asyncio.sleep(current_interval)
    finally:
        listener_task.cancel()
        try:
            await listener_task
        except asyncio.CancelledError:
            pass
