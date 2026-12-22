"""Pydantic schemas for User Management."""

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field

from datasphere.core.constants import UserRole


class UserCreate(BaseModel):
    """Admin-initiated user creation."""

    email: EmailStr
    username: str = Field(min_length=3, max_length=80)
    full_name: str = Field(min_length=2, max_length=150)
    password: str = Field(min_length=8, max_length=128)
    role: UserRole = UserRole.VIEWER
    department: str = "General"


class UserUpdate(BaseModel):
    """Partial user profile or role update."""

    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    department: str | None = None
    role: UserRole | None = None
    is_active: bool | None = None
    preferences_json: dict | None = None


class UserOut(BaseModel):
    """Public user representation (never exposes password hash)."""

    id: str
    tenant_id: str
    email: str
    username: str
    full_name: str
    role: str
    department: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}
