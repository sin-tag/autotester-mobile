from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class ChatSessionStatus(str, Enum):
    ACTIVE = "active"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ChatSession(BaseModel):
    id: Optional[str] = Field(None, alias="_id")
    user_id: str
    team_id: Optional[str] = None
    device_serial: str
    llm_provider_id: str
    title: str = ""
    status: ChatSessionStatus = ChatSessionStatus.ACTIVE
    app_package: Optional[str] = None
    total_cost_usd: float = 0.0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    model_config = {"populate_by_name": True}


class ChatSessionCreate(BaseModel):
    device_serial: str
    llm_provider_id: str
    app_package: Optional[str] = None
