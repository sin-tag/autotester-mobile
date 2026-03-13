from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import get_current_user
from app.models.chat_message import SendMessageRequest
from app.models.chat_session import ChatSessionCreate
from app.services import chat_service

router = APIRouter()


@router.post("/sessions", status_code=status.HTTP_201_CREATED)
async def create_session(data: ChatSessionCreate, user: dict = Depends(get_current_user)):
    session = await chat_service.create_session(
        user_id=user["id"],
        device_serial=data.device_serial,
        llm_provider_id=data.llm_provider_id,
        app_package=data.app_package,
    )
    return session


@router.get("/sessions")
async def list_sessions(user: dict = Depends(get_current_user)):
    return await chat_service.list_sessions(user["id"])


@router.get("/sessions/{session_id}")
async def get_session(session_id: str, user: dict = Depends(get_current_user)):
    result = await chat_service.get_session_with_messages(session_id)
    if not result:
        raise HTTPException(status_code=404, detail="Session not found")
    if result["session"]["user_id"] != user["id"]:
        raise HTTPException(status_code=403, detail="Access denied")
    return result


@router.delete("/sessions/{session_id}")
async def delete_session(session_id: str, user: dict = Depends(get_current_user)):
    session = await chat_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    if session["user_id"] != user["id"]:
        raise HTTPException(status_code=403, detail="Access denied")
    await chat_service.delete_session(session_id)
    return {"message": "Session deleted"}


@router.post("/sessions/{session_id}/messages", status_code=status.HTTP_202_ACCEPTED)
async def send_message(
    session_id: str,
    data: SendMessageRequest,
    user: dict = Depends(get_current_user),
):
    try:
        message_id = await chat_service.send_message(session_id, user["id"], data.content)
        return {"message_id": message_id}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/sessions/{session_id}/cancel")
async def cancel_execution(session_id: str, user: dict = Depends(get_current_user)):
    await chat_service.cancel_execution(session_id)
    return {"message": "Cancellation requested"}
