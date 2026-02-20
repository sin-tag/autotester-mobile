from datetime import datetime, timezone
from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, Field


class TestRunStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TestRun(BaseModel):
    id: Optional[str] = Field(None, alias="_id")
    name: str = ""
    test_case_ids: list[str] = []
    device_serial: str = ""
    apk_build_id: Optional[str] = None
    status: TestRunStatus = TestRunStatus.PENDING
    llm_provider_id: str = ""
    total_cases: int = 0
    passed: int = 0
    failed: int = 0
    skipped: int = 0
    total_cost_usd: float = 0.0
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    triggered_by: Literal["manual", "cicd", "schedule"] = "manual"
    cicd_metadata: Optional[dict] = None

    model_config = {"populate_by_name": True}


class TestRunCreate(BaseModel):
    name: str = ""
    test_case_ids: list[str]
    device_serial: str
    llm_provider_id: str
    apk_build_id: Optional[str] = None
    triggered_by: Literal["manual", "cicd", "schedule"] = "manual"
