"""Pydantic schemas for authentication, tokens, and API keys."""

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    """Email/username and password login payload."""

    email: EmailStr
    password: str = Field(min_length=1)
    ip_address: str = Field(default="127.0.0.1")
    user_agent: str = Field(default="DataSphereClient")


class RegisterRequest(BaseModel):
    """User registration payload."""

    email: EmailStr
    username: str = Field(min_length=3, max_length=80)
    full_name: str = Field(min_length=2, max_length=150)
    password: str = Field(min_length=8, max_length=128)
    tenant_slug: str = Field(default="datasphere-corp")
    department: str = Field(default="General")


class RefreshRequest(BaseModel):
    """Refresh token exchange payload."""

    refresh_token: str


class TokenResponse(BaseModel):
    """JWT access + refresh token pair."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in_seconds: int
    user_id: str
    tenant_id: str
    role: str


class ApiKeyCreateRequest(BaseModel):
    """Request to create a local service API key."""

    name: str = Field(min_length=2, max_length=120)


class ApiKeyResponse(BaseModel):
    """API key metadata (raw_key is only returned on creation)."""

    id: str
    name: str
    key_prefix: str
    is_active: bool
    created_at: datetime
    raw_key: str | None = None
