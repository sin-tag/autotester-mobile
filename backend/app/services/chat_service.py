"""Chat session and message management service."""

import asyncio
import logging
from datetime import datetime, timezone
from typing import Optional

from bson import ObjectId

from app.api.v1.ws import get_chat_event_queue, remove_chat_event_queue
from app.config import settings
from app.core.device.android_controller import AndroidController
from app.core.engine.chat_executor import ChatExecutor
from app.core.llm.cost_tracker import CostTracker
from app.core.llm.provider import LLMProvider
from app.db.mongodb import get_database
from app.models.chat_message import MessageRole
from app.services.llm_config_service import get_provider as get_provider_by_id

logger = logging.getLogger(__name__)

# Track running executors for cancellation
_running_executors: dict[str, ChatExecutor] = {}


async def create_session(user_id: str, device_serial: str, llm_provider_id: str, app_package: Optional[str] = None) -> dict:
    db = get_database()
    now = datetime.now(timezone.utc)
    doc = {
        "user_id": user_id,
        "team_id": None,
        "device_serial": device_serial,
        "llm_provider_id": llm_provider_id,
        "title": "",
        "status": "active",
        "app_package": app_package,
        "total_cost_usd": 0.0,
        "created_at": now,
        "updated_at": now,
    }
    result = await db.chat_sessions.insert_one(doc)
    doc["_id"] = result.inserted_id
    doc["id"] = str(result.inserted_id)
    return doc


async def list_sessions(user_id: str) -> list[dict]:
    db = get_database()
    cursor = db.chat_sessions.find({"user_id": user_id}).sort("created_at", -1)
    sessions = []
    async for doc in cursor:
        doc["id"] = str(doc["_id"])
        sessions.append(doc)
    return sessions


async def get_session(session_id: str) -> Optional[dict]:
    db = get_database()
    doc = await db.chat_sessions.find_one({"_id": ObjectId(session_id)})
    if doc:
        doc["id"] = str(doc["_id"])
    return doc


async def get_session_with_messages(session_id: str) -> Optional[dict]:
    db = get_database()
    session = await get_session(session_id)
    if not session:
        return None

    cursor = db.chat_messages.find({"session_id": session_id}).sort("created_at", 1)
    messages = []
    async for doc in cursor:
        doc["id"] = str(doc["_id"])
        messages.append(doc)

    return {"session": session, "messages": messages}


async def delete_session(session_id: str) -> bool:
    db = get_database()
    result = await db.chat_sessions.delete_one({"_id": ObjectId(session_id)})
    if result.deleted_count:
        await db.chat_messages.delete_many({"session_id": session_id})
        return True
    return False


async def send_message(session_id: str, user_id: str, content: str) -> str:
    """Save user message and trigger background execution."""
    db = get_database()

    # Get session
    session = await get_session(session_id)
    if not session:
        raise ValueError("Session not found")
    if session["user_id"] != user_id:
        raise ValueError("Not your session")

    # Save user message
    now = datetime.now(timezone.utc)
    user_msg = {
        "session_id": session_id,
        "role": MessageRole.USER.value,
        "content": content,
        "task_list": None,
        "screenshots": [],
        "cost_usd": 0.0,
        "created_at": now,
    }
    result = await db.chat_messages.insert_one(user_msg)
    message_id = str(result.inserted_id)

    # Update session title from first message
    if not session.get("title"):
        title = content[:60] + ("..." if len(content) > 60 else "")
        await db.chat_sessions.update_one(
            {"_id": ObjectId(session_id)},
            {"$set": {"title": title, "updated_at": now}},
        )

    # Build history summary for context
    history_summary = await _build_history_summary(session_id)

    # Spawn background execution
    asyncio.create_task(
        _execute_chat(session, message_id, content, history_summary)
    )

    return message_id


async def cancel_execution(session_id: str):
    executor = _running_executors.get(session_id)
    if executor:
        executor.cancel()


async def _execute_chat(session: dict, message_id: str, content: str, history_summary: str):
    """Background task: run chat executor."""
    session_id = session["id"]
    event_queue = get_chat_event_queue(session_id)

    # Get LLM provider config
    provider_config = await get_provider_by_id(session["llm_provider_id"])
    if not provider_config:
        await event_queue.put({"type": "execution_error", "message_id": message_id, "error": "LLM provider not found"})
        return

    from app.models.llm_provider import LLMProviderConfig
    config = LLMProviderConfig(**provider_config)
    cost_tracker = CostTracker()
    llm = LLMProvider(config, cost_tracker)

    controller = AndroidController(session["device_serial"], adb_path=settings.ADB_PATH)

    executor = ChatExecutor(
        controller=controller,
        llm=llm,
        session_id=session_id,
        event_queue=event_queue,
        screenshot_dir=settings.SCREENSHOT_STORAGE_DIR,
    )
    _running_executors[session_id] = executor

    try:
        await executor.execute_message(content, message_id, history_summary)
    finally:
        _running_executors.pop(session_id, None)


async def _build_history_summary(session_id: str, limit: int = 10) -> str:
    """Build a summary of recent conversation for context."""
    db = get_database()
    cursor = db.chat_messages.find({"session_id": session_id}).sort("created_at", -1).limit(limit)
    messages = []
    async for doc in cursor:
        role = doc["role"]
        content = doc["content"][:200]
        messages.append(f"{role}: {content}")

    messages.reverse()
    return "\n".join(messages) if messages else ""
