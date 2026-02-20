from fastapi import APIRouter
from fastapi.responses import FileResponse

from app.config import settings
from app.core.device.android_controller import AndroidController
from app.services.device_service import get_all_devices, get_device, refresh_devices

router = APIRouter()


@router.get("")
async def list_devices():
    """List all known devices."""
    return await get_all_devices()


@router.post("/refresh")
async def refresh():
    """Scan ADB for connected devices and sync with database."""
    devices = await refresh_devices()
    return {"devices": devices, "count": len(devices)}


@router.get("/{serial}")
async def device_detail(serial: str):
    device = await get_device(serial)
    if not device:
        return {"error": "Device not found"}, 404
    return device


@router.get("/{serial}/screenshot")
async def device_screenshot(serial: str):
    """Capture and return a screenshot from the device."""
    ctrl = AndroidController(serial=serial, adb_path=settings.ADB_PATH)
    save_path = f"{settings.SCREENSHOT_STORAGE_DIR}/{serial}_live.png"
    result = await ctrl.get_screenshot(save_path)
    if result:
        return FileResponse(result, media_type="image/jpeg")
    return {"error": "Failed to capture screenshot"}, 500
