from fastapi import APIRouter

from app.services.system_service import check_adb, get_system_status, list_adb_devices

router = APIRouter()


@router.get("/status")
async def system_status():
    """Full system status: OS info, ADB installation, connected devices."""
    return await get_system_status()


@router.get("/health")
async def health_check():
    """Simple health check endpoint."""
    return {"status": "ok"}


@router.get("/adb-check")
async def adb_check():
    """Detailed ADB status and connected devices."""
    adb_info = await check_adb()
    devices = await list_adb_devices()
    return {"adb": adb_info, "devices": devices}
