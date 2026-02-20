from typing import Optional

from fastapi import APIRouter, HTTPException

from app.models.test_run import TestRunCreate
from app.services.test_run_service import (
    cancel_test_run,
    create_test_run,
    get_run_results,
    get_test_run,
    list_test_runs,
)

router = APIRouter()


@router.get("")
async def list_runs(status: Optional[str] = None, skip: int = 0, limit: int = 20):
    """List test runs with optional status filter."""
    return await list_test_runs(status=status, skip=skip, limit=limit)


@router.post("")
async def create_run(data: TestRunCreate):
    """Create and start a new test run."""
    return await create_test_run(data)


@router.get("/{run_id}")
async def get_run(run_id: str):
    run = await get_test_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Test run not found")
    return run


@router.get("/{run_id}/results")
async def get_results(run_id: str):
    """Get all test results for a run."""
    return await get_run_results(run_id)


@router.post("/{run_id}/cancel")
async def cancel_run(run_id: str):
    success = await cancel_test_run(run_id)
    if not success:
        raise HTTPException(status_code=400, detail="Run not found or not running")
    return {"cancelled": True}
