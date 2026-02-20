"""Records LLM costs per call using LiteLLM's built-in cost calculation.

Instead of hard-coding pricing tables (like MobileAgent-E's api.py),
we use litellm.completion_cost() which knows pricing for 100+ providers.
"""

import logging
from datetime import datetime, timezone
from typing import Optional

import litellm
from bson import ObjectId

from app.db.mongodb import get_database

logger = logging.getLogger(__name__)


class CostTracker:
    async def record(
        self,
        test_run_id: str,
        test_case_id: Optional[str],
        provider: str,
        model: str,
        is_vision_call: bool,
        prompt_tokens: int,
        completion_tokens: int,
        agent_role: str,
    ) -> float:
        """Record a single LLM call cost. Returns total cost in USD."""
        model_str = f"{provider}/{model}" if "/" not in model else model

        try:
            total_cost = litellm.completion_cost(
                model=model_str,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
            )
            prompt_cost = litellm.completion_cost(
                model=model_str,
                prompt_tokens=prompt_tokens,
                completion_tokens=0,
            )
            completion_cost = total_cost - prompt_cost
        except Exception:
            logger.warning("Could not calculate cost for model %s, using 0", model_str)
            total_cost = 0.0
            prompt_cost = 0.0
            completion_cost = 0.0

        record = {
            "test_run_id": test_run_id,
            "test_case_id": test_case_id,
            "provider": provider,
            "model": model,
            "is_vision_call": is_vision_call,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": prompt_tokens + completion_tokens,
            "prompt_cost_usd": prompt_cost,
            "completion_cost_usd": completion_cost,
            "total_cost_usd": total_cost,
            "agent_role": agent_role,
            "timestamp": datetime.now(timezone.utc),
        }

        db = get_database()
        await db.llm_costs.insert_one(record)

        # Update running total on the test run
        if test_run_id:
            await db.test_runs.update_one(
                {"_id": ObjectId(test_run_id)},
                {"$inc": {"total_cost_usd": total_cost}},
            )

        return total_cost
