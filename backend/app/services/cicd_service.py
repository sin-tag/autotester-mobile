from datetime import datetime, timezone

from bson import ObjectId

from app.core.device.apk_handler import APKHandler
from app.db.mongodb import get_database


async def upload_apk(content: bytes, filename: str, metadata: dict | None = None) -> dict:
    handler = APKHandler()
    info = await handler.save_upload(content, filename)
    info["uploaded_at"] = datetime.now(timezone.utc)
    if metadata:
        info["cicd_metadata"] = metadata

    db = get_database()
    result = await db.apk_builds.insert_one(info)
    info["_id"] = str(result.inserted_id)
    return info


async def download_apk_from_url(url: str, metadata: dict | None = None) -> dict:
    handler = APKHandler()
    info = await handler.download_from_url(url)
    info["uploaded_at"] = datetime.now(timezone.utc)
    if metadata:
        info["cicd_metadata"] = metadata

    db = get_database()
    result = await db.apk_builds.insert_one(info)
    info["_id"] = str(result.inserted_id)
    return info


async def list_apk_builds(skip: int = 0, limit: int = 20) -> list[dict]:
    db = get_database()
    builds = []
    async for doc in db.apk_builds.find().sort("uploaded_at", -1).skip(skip).limit(limit):
        doc["_id"] = str(doc["_id"])
        builds.append(doc)
    return builds


async def get_apk_build(build_id: str) -> dict | None:
    db = get_database()
    doc = await db.apk_builds.find_one({"_id": ObjectId(build_id)})
    if doc:
        doc["_id"] = str(doc["_id"])
        return doc
    return None
