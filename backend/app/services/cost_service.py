"""Cost aggregation queries for analytics."""

from typing import Optional

from app.db.mongodb import get_database


async def get_costs_by_run(run_id: str) -> list[dict]:
    db = get_database()
    costs = []
    async for doc in db.llm_costs.find({"test_run_id": run_id}).sort("timestamp", 1):
        doc["_id"] = str(doc["_id"])
        costs.append(doc)
    return costs


async def get_costs_by_provider() -> list[dict]:
    db = get_database()
    pipeline = [
        {"$group": {
            "_id": "$provider",
            "total_cost": {"$sum": "$total_cost_usd"},
            "total_calls": {"$sum": 1},
            "total_tokens": {"$sum": "$total_tokens"},
        }},
        {"$sort": {"total_cost": -1}},
    ]
    return [doc async for doc in db.llm_costs.aggregate(pipeline)]


async def get_costs_by_model() -> list[dict]:
    db = get_database()
    pipeline = [
        {"$group": {
            "_id": {"provider": "$provider", "model": "$model"},
            "total_cost": {"$sum": "$total_cost_usd"},
            "total_calls": {"$sum": 1},
            "total_tokens": {"$sum": "$total_tokens"},
        }},
        {"$sort": {"total_cost": -1}},
    ]
    return [doc async for doc in db.llm_costs.aggregate(pipeline)]


async def get_vision_vs_text_costs() -> dict:
    db = get_database()
    pipeline = [
        {"$group": {
            "_id": "$is_vision_call",
            "total_cost": {"$sum": "$total_cost_usd"},
            "total_calls": {"$sum": 1},
            "total_tokens": {"$sum": "$total_tokens"},
        }},
    ]
    result = {"vision": {}, "text": {}}
    async for doc in db.llm_costs.aggregate(pipeline):
        key = "vision" if doc["_id"] else "text"
        result[key] = {
            "total_cost": doc["total_cost"],
            "total_calls": doc["total_calls"],
            "total_tokens": doc["total_tokens"],
        }
    return result


async def get_total_cost() -> float:
    db = get_database()
    pipeline = [{"$group": {"_id": None, "total": {"$sum": "$total_cost_usd"}}}]
    async for doc in db.llm_costs.aggregate(pipeline):
        return doc["total"]
    return 0.0
