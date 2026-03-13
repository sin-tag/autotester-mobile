from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class MessageRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class TaskStep(BaseModel):
    order: int
    description: str
    action_type: Optional[str] = None
    action_args: Optional[dict] = None
    needs_verification: bool = True
    status: TaskStatus = TaskStatus.PENDING
    screenshot_before: Optional[str] = None
    screenshot_after: Optional[str] = None
    ai_observation: Optional[str] = None
    error: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


class ChatMessage(BaseModel):
    id: Optional[str] = Field(None, alias="_id")
    session_id: str
    role: MessageRole
    content: str
    task_list: Optional[list[TaskStep]] = None
    screenshots: list[str] = []
    cost_usd: float = 0.0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    model_config = {"populate_by_name": True}


class SendMessageRequest(BaseModel):
    content: str
