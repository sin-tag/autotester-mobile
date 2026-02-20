from fastapi import APIRouter

from app.services.cost_service import (
    get_costs_by_model,
    get_costs_by_provider,
    get_costs_by_run,
    get_total_cost,
    get_vision_vs_text_costs,
)

router = APIRouter()


@router.get("")
async def cost_summary():
    """Overall cost summary."""
    total = await get_total_cost()
    by_provider = await get_costs_by_provider()
    vision_text = await get_vision_vs_text_costs()
    return {
        "total_cost_usd": total,
        "by_provider": by_provider,
        "vision_vs_text": vision_text,
    }


@router.get("/by-run/{run_id}")
async def costs_for_run(run_id: str):
    return await get_costs_by_run(run_id)


@router.get("/by-provider")
async def costs_by_provider():
    return await get_costs_by_provider()


@router.get("/by-model")
async def costs_by_model():
    return await get_costs_by_model()


@router.get("/vision-vs-text")
async def vision_vs_text():
    return await get_vision_vs_text_costs()
