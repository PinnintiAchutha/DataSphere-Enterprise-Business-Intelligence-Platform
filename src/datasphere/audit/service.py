"""Audit logging service for compliance, security tracking, and activity feeds."""

from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from datasphere.core.constants import AuditAction
from datasphere.database.models import AuditLog


class AuditService:
    """Records and queries immutable tenant-scoped audit trail entries."""

    def record(
        self,
        session: Session,
        *,
        tenant_id: str,
        action: AuditAction | str,
        resource_type: str,
        resource_id: str = "",
        actor_id: str | None = None,
        actor_email: str = "system",
        ip_address: str = "127.0.0.1",
        details: dict[str, Any] | None = None,
    ) -> AuditLog:
        """Persist an audit log entry."""
        entry = AuditLog(
            tenant_id=tenant_id,
            actor_id=actor_id,
            actor_email=actor_email,
            action=action.value if isinstance(action, AuditAction) else action,
            resource_type=resource_type,
            resource_id=resource_id,
            ip_address=ip_address,
            details_json=details or {},
        )
        session.add(entry)
        session.flush()
        return entry

    def query_logs(
        self,
        session: Session,
        tenant_id: str,
        *,
        action: str | None = None,
        resource_type: str | None = None,
        actor_id: str | None = None,
        limit: int = 100,
    ) -> list[AuditLog]:
        """Query audit logs with optional filters."""
        stmt = select(AuditLog).where(AuditLog.tenant_id == tenant_id)
        if action:
            stmt = stmt.where(AuditLog.action == action)
        if resource_type:
            stmt = stmt.where(AuditLog.resource_type == resource_type)
        if actor_id:
            stmt = stmt.where(AuditLog.actor_id == actor_id)
        stmt = stmt.order_by(AuditLog.created_at.desc()).limit(limit)
        return list(session.scalars(stmt).all())

    def summarize_by_action(self, session: Session, tenant_id: str) -> dict[str, int]:
        """Return count of audit events grouped by action."""
        rows = session.execute(
            select(AuditLog.action, func.count(AuditLog.id))
            .where(AuditLog.tenant_id == tenant_id)
            .group_by(AuditLog.action)
        ).all()
        return {str(action): int(count) for action, count in rows}
