from datetime import datetime, timezone
from typing import Optional

from bson import ObjectId

from app.db.mongodb import get_database
from app.models.test_case import (
    LinkType,
    TestCase,
    TestCaseCreate,
    TestCaseLink,
    TestCaseUpdate,
)


def _doc_to_test_case(doc: dict) -> TestCase:
    doc["_id"] = str(doc["_id"])
    return TestCase(**doc)


async def create_test_case(data: TestCaseCreate) -> TestCase:
    db = get_database()
    doc = data.model_dump()
    doc["links"] = []
    doc["is_active"] = True
    now = datetime.now(timezone.utc)
    doc["created_at"] = now
    doc["updated_at"] = now

    result = await db.test_cases.insert_one(doc)
    created = await db.test_cases.find_one({"_id": result.inserted_id})
    return _doc_to_test_case(created)


async def get_test_case(tc_id: str) -> TestCase | None:
    db = get_database()
    doc = await db.test_cases.find_one({"_id": ObjectId(tc_id)})
    if doc:
        return _doc_to_test_case(doc)
    return None


async def update_test_case(tc_id: str, updates: TestCaseUpdate) -> TestCase | None:
    db = get_database()
    update_data = updates.model_dump(exclude_none=True)
    if not update_data:
        return await get_test_case(tc_id)

    update_data["updated_at"] = datetime.now(timezone.utc)

    # Convert steps to dicts if present
    if "steps" in update_data:
        update_data["steps"] = [s.model_dump() for s in updates.steps]

    await db.test_cases.update_one(
        {"_id": ObjectId(tc_id)},
        {"$set": update_data},
    )
    return await get_test_case(tc_id)


async def delete_test_case(tc_id: str) -> bool:
    db = get_database()
    result = await db.test_cases.update_one(
        {"_id": ObjectId(tc_id)},
        {"$set": {"is_active": False, "updated_at": datetime.now(timezone.utc)}},
    )
    return result.modified_count > 0


async def list_test_cases(
    query: Optional[str] = None,
    tags: Optional[list[str]] = None,
    screen_name: Optional[str] = None,
    feature: Optional[str] = None,
    app_package: Optional[str] = None,
    type: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
) -> list[TestCase]:
    db = get_database()
    filter_doc: dict = {"is_active": True}

    if query:
        filter_doc["$text"] = {"$search": query}
    if tags:
        filter_doc["tags"] = {"$all": tags}
    if screen_name:
        filter_doc["screen_name"] = {"$regex": screen_name, "$options": "i"}
    if feature:
        filter_doc["feature"] = {"$regex": feature, "$options": "i"}
    if app_package:
        filter_doc["app_package"] = app_package
    if type:
        filter_doc["type"] = type

    cursor = db.test_cases.find(filter_doc).sort("updated_at", -1).skip(skip).limit(limit)
    return [_doc_to_test_case(doc) async for doc in cursor]


async def add_link(tc_id: str, link: TestCaseLink) -> TestCase | None:
    db = get_database()

    # Add the link
    await db.test_cases.update_one(
        {"_id": ObjectId(tc_id)},
        {
            "$push": {"links": link.model_dump()},
            "$set": {"updated_at": datetime.now(timezone.utc)},
        },
    )

    # Auto-create inverse link for depends_on / prerequisite_for
    inverse_map = {
        LinkType.DEPENDS_ON: LinkType.PREREQUISITE_FOR,
        LinkType.PREREQUISITE_FOR: LinkType.DEPENDS_ON,
    }
    if link.link_type in inverse_map:
        inverse = TestCaseLink(
            target_id=tc_id,
            link_type=inverse_map[link.link_type],
            description=link.description,
        )
        await db.test_cases.update_one(
            {"_id": ObjectId(link.target_id)},
            {
                "$push": {"links": inverse.model_dump()},
                "$set": {"updated_at": datetime.now(timezone.utc)},
            },
        )

    return await get_test_case(tc_id)


async def remove_link(tc_id: str, target_id: str) -> TestCase | None:
    db = get_database()

    # Remove from both sides
    await db.test_cases.update_one(
        {"_id": ObjectId(tc_id)},
        {
            "$pull": {"links": {"target_id": target_id}},
            "$set": {"updated_at": datetime.now(timezone.utc)},
        },
    )
    await db.test_cases.update_one(
        {"_id": ObjectId(target_id)},
        {
            "$pull": {"links": {"target_id": tc_id}},
            "$set": {"updated_at": datetime.now(timezone.utc)},
        },
    )

    return await get_test_case(tc_id)


async def get_dependency_tree(tc_id: str) -> dict:
    """Build the full dependency tree for a test case, following links recursively."""
    visited: set[str] = set()
    tree: dict = {}
    await _build_tree(tc_id, visited, tree)
    return tree


async def _build_tree(tc_id: str, visited: set, tree: dict) -> None:
    if tc_id in visited:
        return
    visited.add(tc_id)

    db = get_database()
    doc = await db.test_cases.find_one({"_id": ObjectId(tc_id)})
    if not doc:
        return

    links = doc.get("links", [])
    deps = [l["target_id"] for l in links if l["link_type"] == LinkType.DEPENDS_ON]
    dependents = [l["target_id"] for l in links if l["link_type"] == LinkType.PREREQUISITE_FOR]

    tree[tc_id] = {
        "title": doc["title"],
        "dependencies": deps,
        "dependents": dependents,
        "blocks": [l["target_id"] for l in links if l["link_type"] == LinkType.BLOCKS],
    }

    for dep_id in deps + dependents:
        await _build_tree(dep_id, visited, tree)
