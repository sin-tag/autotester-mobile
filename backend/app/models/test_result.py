from datetime import datetime, timezone
from typing import Literal, Optional

from pydantic import BaseModel, Field


class StepResult(BaseModel):
    step_order: int
    status: Literal["passed", "failed", "skipped", "error"] = "skipped"
    agent_actions: list[dict] = []
    screenshots: list[str] = []
    llm_calls: int = 0
    cost_usd: float = 0.0
    duration_seconds: float = 0.0
    error_message: Optional[str] = None
    verification_result: Optional[str] = None


class TestResult(BaseModel):
    id: Optional[str] = Field(None, alias="_id")
    test_run_id: str
    test_case_id: str
    status: Literal["passed", "failed", "skipped", "error"] = "skipped"
    step_results: list[StepResult] = []
    total_steps: int = 0
    passed_steps: int = 0
    failed_steps: int = 0
    total_llm_calls: int = 0
    total_cost_usd: float = 0.0
    duration_seconds: float = 0.0
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    model_config = {"populate_by_name": True}
