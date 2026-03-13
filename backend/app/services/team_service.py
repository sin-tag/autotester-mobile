"""Team management service."""

import uuid
from datetime import datetime, timezone
from typing import Optional

from bson import ObjectId

from app.db.mongodb import get_database
from app.models.team import TeamRole


async def create_team(owner_id: str, name: str, description: str = "") -> dict:
    db = get_database()
    now = datetime.now(timezone.utc)
    doc = {
        "name": name,
        "description": description,
        "owner_id": owner_id,
        "members": [
            {"user_id": owner_id, "role": TeamRole.OWNER.value, "joined_at": now}
        ],
        "invite_code": None,
        "created_at": now,
        "updated_at": now,
    }
    result = await db.teams.insert_one(doc)
    doc["_id"] = result.inserted_id
    doc["id"] = str(result.inserted_id)

    # Add team to user's team_ids
    await db.users.update_one(
        {"_id": ObjectId(owner_id)},
        {"$addToSet": {"team_ids": str(result.inserted_id)}},
    )

    return doc


async def list_user_teams(user_id: str) -> list[dict]:
    db = get_database()
    cursor = db.teams.find({"members.user_id": user_id}).sort("created_at", -1)
    teams = []
    async for doc in cursor:
        doc["id"] = str(doc["_id"])
        teams.append(doc)
    return teams


async def get_team(team_id: str) -> Optional[dict]:
    db = get_database()
    doc = await db.teams.find_one({"_id": ObjectId(team_id)})
    if doc:
        doc["id"] = str(doc["_id"])

        # Enrich members with user info
        for member in doc.get("members", []):
            user = await db.users.find_one({"_id": ObjectId(member["user_id"])})
            if user:
                member["username"] = user.get("username", "")
                member["email"] = user.get("email", "")
    return doc


async def update_team(team_id: str, updates: dict) -> Optional[dict]:
    db = get_database()
    updates["updated_at"] = datetime.now(timezone.utc)
    await db.teams.update_one({"_id": ObjectId(team_id)}, {"$set": updates})
    return await get_team(team_id)


async def delete_team(team_id: str, owner_id: str) -> bool:
    db = get_database()
    result = await db.teams.delete_one({"_id": ObjectId(team_id), "owner_id": owner_id})
    if result.deleted_count:
        # Remove team from all members' team_ids
        await db.users.update_many(
            {"team_ids": team_id},
            {"$pull": {"team_ids": team_id}},
        )
        return True
    return False


async def generate_invite_code(team_id: str, user_id: str) -> Optional[str]:
    db = get_database()
    team = await db.teams.find_one({"_id": ObjectId(team_id)})
    if not team:
        return None

    # Check if user is owner or admin
    member = next((m for m in team["members"] if m["user_id"] == user_id), None)
    if not member or member["role"] not in (TeamRole.OWNER.value, TeamRole.ADMIN.value):
        return None

    code = uuid.uuid4().hex[:12]
    await db.teams.update_one(
        {"_id": ObjectId(team_id)},
        {"$set": {"invite_code": code, "updated_at": datetime.now(timezone.utc)}},
    )
    return code


async def join_team(user_id: str, invite_code: str) -> Optional[dict]:
    db = get_database()
    team = await db.teams.find_one({"invite_code": invite_code})
    if not team:
        return None

    # Check if already a member
    if any(m["user_id"] == user_id for m in team["members"]):
        team["id"] = str(team["_id"])
        return team

    now = datetime.now(timezone.utc)
    await db.teams.update_one(
        {"_id": team["_id"]},
        {
            "$push": {"members": {"user_id": user_id, "role": TeamRole.MEMBER.value, "joined_at": now}},
            "$set": {"updated_at": now},
        },
    )
    await db.users.update_one(
        {"_id": ObjectId(user_id)},
        {"$addToSet": {"team_ids": str(team["_id"])}},
    )

    return await get_team(str(team["_id"]))


async def update_member_role(team_id: str, target_user_id: str, new_role: str, requester_id: str) -> bool:
    db = get_database()
    team = await db.teams.find_one({"_id": ObjectId(team_id)})
    if not team:
        return False

    # Check requester is owner or admin
    requester = next((m for m in team["members"] if m["user_id"] == requester_id), None)
    if not requester or requester["role"] not in (TeamRole.OWNER.value, TeamRole.ADMIN.value):
        return False

    # Can't change owner role
    if target_user_id == team["owner_id"] and new_role != TeamRole.OWNER.value:
        return False

    await db.teams.update_one(
        {"_id": ObjectId(team_id), "members.user_id": target_user_id},
        {"$set": {"members.$.role": new_role, "updated_at": datetime.now(timezone.utc)}},
    )
    return True


async def remove_member(team_id: str, target_user_id: str, requester_id: str) -> bool:
    db = get_database()
    team = await db.teams.find_one({"_id": ObjectId(team_id)})
    if not team:
        return False

    # Can't remove the owner
    if target_user_id == team["owner_id"]:
        return False

    # Requester must be owner/admin, or removing themselves
    if target_user_id != requester_id:
        requester = next((m for m in team["members"] if m["user_id"] == requester_id), None)
        if not requester or requester["role"] not in (TeamRole.OWNER.value, TeamRole.ADMIN.value):
            return False

    await db.teams.update_one(
        {"_id": ObjectId(team_id)},
        {
            "$pull": {"members": {"user_id": target_user_id}},
            "$set": {"updated_at": datetime.now(timezone.utc)},
        },
    )
    await db.users.update_one(
        {"_id": ObjectId(target_user_id)},
        {"$pull": {"team_ids": team_id}},
    )
    return True
