"""In-app notification and KPI/quality alert dispatch service."""

from typing import Any

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from datasphere.core.constants import NotificationSeverity
from datasphere.core.exceptions import NotFoundError
from datasphere.database.models import Notification


class NotificationService:
    """Manages tenant and user notifications."""

    def create(
        self,
        session: Session,
        *,
        tenant_id: str,
        title: str,
        message: str,
        severity: NotificationSeverity = NotificationSeverity.INFO,
        user_id: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> Notification:
        """Create and persist a new notification."""
        notif = Notification(
            tenant_id=tenant_id,
            user_id=user_id,
            title=title,
            message=message,
            severity=severity.value,
            metadata_json=metadata or {},
        )
        session.add(notif)
        session.flush()
        return notif

    def list_notifications(
        self,
        session: Session,
        tenant_id: str,
        *,
        user_id: str | None = None,
        unread_only: bool = False,
        limit: int = 50,
    ) -> list[Notification]:
        """List notifications for a tenant (optionally filtered to user or unread)."""
        stmt = select(Notification).where(Notification.tenant_id == tenant_id)
        if user_id is not None:
            stmt = stmt.where(
                (Notification.user_id == user_id) | (Notification.user_id.is_(None))
            )
        if unread_only:
            stmt = stmt.where(Notification.is_read.is_(False))
        stmt = stmt.order_by(Notification.created_at.desc()).limit(limit)
        return list(session.scalars(stmt).all())

    def mark_read(
        self, session: Session, tenant_id: str, notification_id: str
    ) -> Notification:
        """Mark a single notification as read."""
        notif = session.scalar(
            select(Notification).where(
                Notification.id == notification_id,
                Notification.tenant_id == tenant_id,
            )
        )
        if notif is None:
            raise NotFoundError(f"Notification '{notification_id}' not found.")
        notif.is_read = True
        session.flush()
        return notif

    def mark_all_read(
        self, session: Session, tenant_id: str, user_id: str | None = None
    ) -> int:
        """Mark all matching notifications as read and return count updated."""
        stmt = (
            update(Notification)
            .where(Notification.tenant_id == tenant_id, Notification.is_read.is_(False))
            .values(is_read=True)
        )
        if user_id is not None:
            stmt = stmt.where(
                (Notification.user_id == user_id) | (Notification.user_id.is_(None))
            )
        res = session.execute(stmt)
        session.flush()
        return int(res.rowcount or 0)
