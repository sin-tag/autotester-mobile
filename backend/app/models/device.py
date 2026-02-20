from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class DeviceStatus(str, Enum):
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    BUSY = "busy"
    ERROR = "error"


class Device(BaseModel):
    id: Optional[str] = Field(None, alias="_id")
    serial: str
    name: str = ""
    model: Optional[str] = None
    brand: Optional[str] = None
    android_version: Optional[str] = None
    sdk_version: Optional[str] = None
    screen_width: int = 1080
    screen_height: int = 2340
    status: DeviceStatus = DeviceStatus.DISCONNECTED
    is_emulator: bool = False
    last_seen: Optional[datetime] = None
    current_run_id: Optional[str] = None

    model_config = {"populate_by_name": True}
