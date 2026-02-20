from datetime import datetime, timezone

from app.config import settings
from app.core.device.android_controller import AndroidController
from app.db.mongodb import get_database
from app.models.device import Device, DeviceStatus
from app.services.system_service import list_adb_devices


async def refresh_devices() -> list[Device]:
    """Scan ADB for connected devices and sync with database."""
    db = get_database()
    adb_devices = await list_adb_devices()

    # Mark all existing devices as disconnected first
    await db.devices.update_many({}, {"$set": {"status": DeviceStatus.DISCONNECTED}})

    devices = []
    for adb_dev in adb_devices:
        serial = adb_dev["serial"]
        is_emu = adb_dev.get("is_emulator", False)

        # Get detailed info from device
        ctrl = AndroidController(serial=serial, adb_path=settings.ADB_PATH)
        info = await ctrl.get_device_info()

        device_data = {
            "serial": serial,
            "name": info.get("model", serial),
            "model": info.get("model"),
            "brand": info.get("brand"),
            "android_version": info.get("android_version"),
            "sdk_version": info.get("sdk_version"),
            "screen_width": info.get("screen_width", 1080),
            "screen_height": info.get("screen_height", 2340),
            "status": DeviceStatus.CONNECTED if adb_dev["state"] == "device" else DeviceStatus.ERROR,
            "is_emulator": is_emu,
            "last_seen": datetime.now(timezone.utc),
        }

        # Upsert by serial
        await db.devices.update_one(
            {"serial": serial},
            {"$set": device_data},
            upsert=True,
        )

        doc = await db.devices.find_one({"serial": serial})
        if doc:
            doc["_id"] = str(doc["_id"])
            devices.append(Device(**doc))

    return devices


async def get_all_devices() -> list[Device]:
    db = get_database()
    devices = []
    async for doc in db.devices.find().sort("last_seen", -1):
        doc["_id"] = str(doc["_id"])
        devices.append(Device(**doc))
    return devices


async def get_device(serial: str) -> Device | None:
    db = get_database()
    doc = await db.devices.find_one({"serial": serial})
    if doc:
        doc["_id"] = str(doc["_id"])
        return Device(**doc)
    return None
