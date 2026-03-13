from datetime import datetime, timezone
from typing import Optional

from bson import ObjectId

from app.core.auth.password import hash_password, verify_password
from app.db.mongodb import get_database
from app.models.user import UserCreate, UserResponse


def _to_response(doc: dict) -> UserResponse:
    doc["id"] = str(doc["_id"])
    return UserResponse(**doc)


async def get_user_by_email(email: str) -> Optional[dict]:
    db = get_database()
    return await db.users.find_one({"email": email})


async def get_user_by_username(username: str) -> Optional[dict]:
    db = get_database()
    return await db.users.find_one({"username": username})


async def get_user_by_id(user_id: str) -> Optional[dict]:
    db = get_database()
    return await db.users.find_one({"_id": ObjectId(user_id)})


async def register(data: UserCreate) -> UserResponse:
    db = get_database()

    if await get_user_by_email(data.email):
        raise ValueError("Email already registered")
    if await get_user_by_username(data.username):
        raise ValueError("Username already taken")

    now = datetime.now(timezone.utc)
    doc = {
        "email": data.email,
        "username": data.username,
        "hashed_password": hash_password(data.password),
        "full_name": data.full_name,
        "avatar_url": None,
        "is_active": True,
        "is_superuser": False,
        "team_ids": [],
        "created_at": now,
        "updated_at": now,
    }
    result = await db.users.insert_one(doc)
    doc["_id"] = result.inserted_id
    return _to_response(doc)


async def authenticate(email: str, password: str) -> Optional[dict]:
    """Verify credentials. Returns user doc or None."""
    user = await get_user_by_email(email)
    if not user:
        return None
    if not verify_password(password, user["hashed_password"]):
        return None
    if not user.get("is_active", True):
        return None
    return user


async def update_profile(user_id: str, updates: dict) -> UserResponse:
    db = get_database()
    updates["updated_at"] = datetime.now(timezone.utc)
    await db.users.update_one({"_id": ObjectId(user_id)}, {"$set": updates})
    doc = await db.users.find_one({"_id": ObjectId(user_id)})
    return _to_response(doc)


async def change_password(user_id: str, current_password: str, new_password: str) -> bool:
    user = await get_user_by_id(user_id)
    if not user:
        return False
    if not verify_password(current_password, user["hashed_password"]):
        return False
    db = get_database()
    await db.users.update_one(
        {"_id": ObjectId(user_id)},
        {"$set": {
            "hashed_password": hash_password(new_password),
            "updated_at": datetime.now(timezone.utc),
        }},
    )
    return True
