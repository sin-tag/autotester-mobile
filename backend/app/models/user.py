from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class User(BaseModel):
    id: Optional[str] = Field(None, alias="_id")
    email: str
    username: str
    hashed_password: str
    full_name: str = ""
    avatar_url: Optional[str] = None
    is_active: bool = True
    is_superuser: bool = False
    team_ids: list[str] = []
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    model_config = {"populate_by_name": True}


class UserCreate(BaseModel):
    email: EmailStr
    username: str = Field(min_length=3, max_length=32, pattern=r"^[a-zA-Z0-9_-]+$")
    password: str = Field(min_length=6, max_length=128)
    full_name: str = ""


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    avatar_url: Optional[str] = None


class ChangePassword(BaseModel):
    current_password: str
    new_password: str = Field(min_length=6, max_length=128)


class UserResponse(BaseModel):
    """User data returned to clients (no password)."""
    id: str
    email: str
    username: str
    full_name: str
    avatar_url: Optional[str] = None
    is_active: bool
    is_superuser: bool
    team_ids: list[str] = []
    created_at: datetime
    updated_at: datetime
