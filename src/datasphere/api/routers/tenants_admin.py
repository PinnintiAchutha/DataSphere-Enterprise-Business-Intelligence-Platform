"""Tenants, Workspaces, Audit, Notifications, and Admin API routers."""

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from datasphere.admin.service import AdminService
from datasphere.audit.service import AuditService
from datasphere.auth.dependencies import get_current_user, require_permission_dep
from datasphere.core.config import Settings, get_settings
from datasphere.core.constants import Permission
from datasphere.database.models import User
from datasphere.database.session import get_db_session
from datasphere.notifications.service import NotificationService
from datasphere.tenants.schemas import TenantCreate, TenantOut, WorkspaceCreate, WorkspaceOut
from datasphere.tenants.service import TenantService

tenants_router = APIRouter(prefix="/tenants", tags=["Tenants & Workspaces"])
admin_router = APIRouter(prefix="/admin", tags=["Administration & Audit"])


class SettingUpdatePayload(BaseModel):
    """System setting key/value payload."""

    value: dict[str, Any]
    description: str = ""


@tenants_router.get("", response_model=list[TenantOut])
def list_tenants(
    _user: User = Depends(require_permission_dep(Permission.TENANTS_READ)),
    session: Session = Depends(get_db_session),
) -> list:
    """List organizations."""
    return TenantService().list_tenants(session)


@tenants_router.post("", response_model=TenantOut, status_code=201)
def create_tenant(
    payload: TenantCreate,
    _user: User = Depends(require_permission_dep(Permission.TENANTS_WRITE)),
    session: Session = Depends(get_db_session),
) -> Any:
    """Create a new multi-tenant organization."""
    return TenantService().create_tenant(session, payload)


@tenants_router.get("/workspaces", response_model=list[WorkspaceOut])
def list_workspaces(
    current_user: User = Depends(require_permission_dep(Permission.WORKSPACES_READ)),
    session: Session = Depends(get_db_session),
) -> list:
    """List active workspaces for current tenant."""
    return TenantService().list_workspaces(session, current_user.tenant_id)


@tenants_router.post("/workspaces", response_model=WorkspaceOut, status_code=201)
def create_workspace(
    payload: WorkspaceCreate,
    current_user: User = Depends(require_permission_dep(Permission.WORKSPACES_WRITE)),
    session: Session = Depends(get_db_session),
) -> Any:
    """Create a new workspace inside current tenant."""
    return TenantService().create_workspace(session, current_user.tenant_id, payload)


@tenants_router.get("/quota")
def get_quota(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> dict[str, int]:
    """Return tenant resource quota usage."""
    return TenantService().get_quota_usage(session, current_user.tenant_id)


@admin_router.get("/diagnostics")
def get_diagnostics(
    _user: User = Depends(require_permission_dep(Permission.ADMIN_SETTINGS)),
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """Return platform runtime diagnostics and database counts."""
    return AdminService(settings).get_platform_diagnostics(session)


@admin_router.put("/settings/{key}")
def update_setting(
    key: str,
    payload: SettingUpdatePayload,
    _user: User = Depends(require_permission_dep(Permission.ADMIN_SETTINGS)),
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """Create or update a persisted system setting."""
    row = AdminService(settings).set_setting(
        session, key, payload.value, payload.description
    )
    return {"key": row.key, "value": row.value_json, "description": row.description}


@admin_router.get("/audit-logs")
def get_audit_logs(
    action: str | None = None,
    resource_type: str | None = None,
    limit: int = 100,
    current_user: User = Depends(require_permission_dep(Permission.AUDIT_READ)),
    session: Session = Depends(get_db_session),
) -> list[dict[str, Any]]:
    """Query tenant audit logs."""
    logs = AuditService().query_logs(
        session,
        current_user.tenant_id,
        action=action,
        resource_type=resource_type,
        limit=limit,
    )
    return [
        {
            "id": entry.id,
            "actor_email": entry.actor_email,
            "action": entry.action,
            "resource_type": entry.resource_type,
            "resource_id": entry.resource_id,
            "created_at": entry.created_at.isoformat(),
        }
        for entry in logs
    ]


@admin_router.get("/notifications")
def list_notifications(
    unread_only: bool = False,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> list[dict[str, Any]]:
    """List notifications for current user/tenant."""
    items = NotificationService().list_notifications(
        session,
        current_user.tenant_id,
        user_id=current_user.id,
        unread_only=unread_only,
    )
    return [
        {
            "id": n.id,
            "title": n.title,
            "message": n.message,
            "severity": n.severity,
            "is_read": n.is_read,
            "created_at": n.created_at.isoformat(),
        }
        for n in items
    ]
