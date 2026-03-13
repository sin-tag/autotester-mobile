from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import get_current_user
from app.models.team import TeamCreate, TeamUpdate
from app.services import team_service

router = APIRouter()


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_team(data: TeamCreate, user: dict = Depends(get_current_user)):
    return await team_service.create_team(user["id"], data.name, data.description)


@router.get("")
async def list_teams(user: dict = Depends(get_current_user)):
    return await team_service.list_user_teams(user["id"])


@router.get("/{team_id}")
async def get_team(team_id: str, user: dict = Depends(get_current_user)):
    team = await team_service.get_team(team_id)
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    if not any(m["user_id"] == user["id"] for m in team.get("members", [])):
        raise HTTPException(status_code=403, detail="Not a member")
    return team


@router.put("/{team_id}")
async def update_team(team_id: str, data: TeamUpdate, user: dict = Depends(get_current_user)):
    team = await team_service.get_team(team_id)
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    member = next((m for m in team["members"] if m["user_id"] == user["id"]), None)
    if not member or member["role"] not in ("owner", "admin"):
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    updates = data.model_dump(exclude_none=True)
    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")
    return await team_service.update_team(team_id, updates)


@router.delete("/{team_id}")
async def delete_team(team_id: str, user: dict = Depends(get_current_user)):
    if not await team_service.delete_team(team_id, user["id"]):
        raise HTTPException(status_code=403, detail="Only the owner can delete the team")
    return {"message": "Team deleted"}


@router.post("/{team_id}/invite")
async def generate_invite(team_id: str, user: dict = Depends(get_current_user)):
    code = await team_service.generate_invite_code(team_id, user["id"])
    if not code:
        raise HTTPException(status_code=403, detail="Not authorized to generate invites")
    return {"invite_code": code}


@router.post("/join")
async def join_team(data: dict, user: dict = Depends(get_current_user)):
    invite_code = data.get("invite_code", "")
    if not invite_code:
        raise HTTPException(status_code=400, detail="Invite code required")
    team = await team_service.join_team(user["id"], invite_code)
    if not team:
        raise HTTPException(status_code=404, detail="Invalid invite code")
    return team


@router.put("/{team_id}/members/{user_id}")
async def update_member_role(
    team_id: str, user_id: str, data: dict, user: dict = Depends(get_current_user)
):
    role = data.get("role", "")
    if role not in ("admin", "member", "viewer"):
        raise HTTPException(status_code=400, detail="Invalid role")
    if not await team_service.update_member_role(team_id, user_id, role, user["id"]):
        raise HTTPException(status_code=403, detail="Not authorized")
    return {"message": "Role updated"}


@router.delete("/{team_id}/members/{user_id}")
async def remove_member(
    team_id: str, user_id: str, user: dict = Depends(get_current_user)
):
    if not await team_service.remove_member(team_id, user_id, user["id"]):
        raise HTTPException(status_code=403, detail="Not authorized")
    return {"message": "Member removed"}
