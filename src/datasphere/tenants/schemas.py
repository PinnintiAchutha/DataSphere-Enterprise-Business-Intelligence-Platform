"""Pydantic schemas for Multi-Tenant Organization and Workspace Management."""

from datetime import datetime

from pydantic import BaseModel, Field


class TenantCreate(BaseModel):
    """Create a new enterprise tenant organization."""

    name: str = Field(min_length=2, max_length=150)
    slug: str = Field(min_length=2, max_length=100, pattern=r"^[a-z0-9-]+$")
    industry: str = "Technology"
    plan_tier: str = "enterprise"
    max_users: int = Field(default=250, ge=1)
    max_datasets: int = Field(default=500, ge=1)


class TenantOut(BaseModel):
    """Tenant summary response."""

    id: str
    name: str
    slug: str
    industry: str
    plan_tier: str
    max_users: int
    max_datasets: int
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class WorkspaceCreate(BaseModel):
    """Create a collaborative BI workspace within a tenant."""

    name: str = Field(min_length=2, max_length=150)
    slug: str = Field(min_length=2, max_length=100, pattern=r"^[a-z0-9-]+$")
    description: str = ""
    is_default: bool = False


class WorkspaceOut(BaseModel):
    """Workspace response model."""

    id: str
    tenant_id: str
    name: str
    slug: str
    description: str
    is_default: bool
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}
