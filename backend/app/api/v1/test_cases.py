from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from app.models.test_case import TestCaseCreate, TestCaseLink, TestCaseUpdate
from app.services.test_case_service import (
    add_link,
    create_test_case,
    delete_test_case,
    get_dependency_tree,
    get_test_case,
    list_test_cases,
    remove_link,
    update_test_case,
)

router = APIRouter()


@router.get("")
async def list_cases(
    q: Optional[str] = None,
    tags: Optional[str] = Query(None, description="Comma-separated tags"),
    screen_name: Optional[str] = None,
    feature: Optional[str] = None,
    app_package: Optional[str] = None,
    type: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
):
    """List test cases with optional filtering and search."""
    tag_list = [t.strip() for t in tags.split(",")] if tags else None
    return await list_test_cases(
        query=q,
        tags=tag_list,
        screen_name=screen_name,
        feature=feature,
        app_package=app_package,
        type=type,
        skip=skip,
        limit=limit,
    )


@router.post("")
async def create_case(data: TestCaseCreate):
    """Create a new test case."""
    return await create_test_case(data)


@router.get("/{tc_id}")
async def get_case(tc_id: str):
    tc = await get_test_case(tc_id)
    if not tc:
        raise HTTPException(status_code=404, detail="Test case not found")
    return tc


@router.put("/{tc_id}")
async def update_case(tc_id: str, updates: TestCaseUpdate):
    tc = await update_test_case(tc_id, updates)
    if not tc:
        raise HTTPException(status_code=404, detail="Test case not found")
    return tc


@router.delete("/{tc_id}")
async def delete_case(tc_id: str):
    success = await delete_test_case(tc_id)
    if not success:
        raise HTTPException(status_code=404, detail="Test case not found")
    return {"deleted": True}


@router.post("/{tc_id}/links")
async def add_case_link(tc_id: str, link: TestCaseLink):
    """Add a dependency/relationship link to another test case."""
    tc = await add_link(tc_id, link)
    if not tc:
        raise HTTPException(status_code=404, detail="Test case not found")
    return tc


@router.delete("/{tc_id}/links/{target_id}")
async def remove_case_link(tc_id: str, target_id: str):
    """Remove a link between two test cases."""
    tc = await remove_link(tc_id, target_id)
    if not tc:
        raise HTTPException(status_code=404, detail="Test case not found")
    return tc


@router.get("/{tc_id}/dependencies")
async def get_case_dependencies(tc_id: str):
    """Get the full dependency tree for a test case."""
    return await get_dependency_tree(tc_id)
