from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, Field


class LLMCostRecord(BaseModel):
    id: Optional[str] = Field(None, alias="_id")
    test_run_id: str
    test_case_id: Optional[str] = None
    provider: str
    model: str
    is_vision_call: bool = False
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    prompt_cost_usd: float = 0.0
    completion_cost_usd: float = 0.0
    total_cost_usd: float = 0.0
    agent_role: str = ""  # "planner", "executor", "reflector", "notetaker", "verifier"
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    model_config = {"populate_by_name": True}
