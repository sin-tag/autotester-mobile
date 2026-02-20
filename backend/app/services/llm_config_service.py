from datetime import datetime, timezone

from bson import ObjectId

from app.core.llm.cost_tracker import CostTracker
from app.core.llm.provider import LLMProvider
from app.db.mongodb import get_database
from app.models.llm_provider import LLMProviderConfig


async def create_provider(config: LLMProviderConfig) -> dict:
    db = get_database()
    data = config.model_dump(exclude={"id"})
    data["created_at"] = datetime.now(timezone.utc)
    data["updated_at"] = datetime.now(timezone.utc)

    # If this is set as default, unset other defaults
    if data.get("is_default"):
        await db.llm_providers.update_many({}, {"$set": {"is_default": False}})

    result = await db.llm_providers.insert_one(data)
    return {"id": str(result.inserted_id), **data}


async def get_all_providers() -> list[dict]:
    db = get_database()
    providers = []
    async for doc in db.llm_providers.find():
        doc["_id"] = str(doc["_id"])
        # Mask API key for security
        if doc.get("api_key"):
            key = doc["api_key"]
            doc["api_key_masked"] = f"{key[:8]}...{key[-4:]}" if len(key) > 12 else "***"
        providers.append(doc)
    return providers


async def get_provider(provider_id: str) -> dict | None:
    db = get_database()
    doc = await db.llm_providers.find_one({"_id": ObjectId(provider_id)})
    if doc:
        doc["_id"] = str(doc["_id"])
        return doc
    return None


async def update_provider(provider_id: str, updates: dict) -> dict | None:
    db = get_database()
    updates["updated_at"] = datetime.now(timezone.utc)

    if updates.get("is_default"):
        await db.llm_providers.update_many({}, {"$set": {"is_default": False}})

    await db.llm_providers.update_one(
        {"_id": ObjectId(provider_id)},
        {"$set": updates},
    )
    return await get_provider(provider_id)


async def delete_provider(provider_id: str) -> bool:
    db = get_database()
    result = await db.llm_providers.delete_one({"_id": ObjectId(provider_id)})
    return result.deleted_count > 0


async def test_provider_connection(provider_id: str) -> dict:
    doc = await get_provider(provider_id)
    if not doc:
        return {"success": False, "error": "Provider not found"}

    config = LLMProviderConfig(**doc)
    cost_tracker = CostTracker()
    provider = LLMProvider(config=config, cost_tracker=cost_tracker)
    return await provider.test_connection()


async def get_default_provider() -> LLMProviderConfig | None:
    db = get_database()
    doc = await db.llm_providers.find_one({"is_default": True, "is_active": True})
    if not doc:
        # Fallback to any active provider
        doc = await db.llm_providers.find_one({"is_active": True})
    if doc:
        doc["_id"] = str(doc["_id"])
        return LLMProviderConfig(**doc)
    return None
