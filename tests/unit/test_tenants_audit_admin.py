"""Unit tests for TenantService, AuditService, NotificationService, and AdminService."""

import pytest

from datasphere.admin.service import AdminService
from datasphere.audit.service import AuditService
from datasphere.core.config import Settings
from datasphere.core.constants import AuditAction, NotificationSeverity
from datasphere.core.exceptions import ConflictError
from datasphere.database.seed import seed_database
from datasphere.database.session import DatabaseManager
from datasphere.notifications.service import NotificationService
from datasphere.tenants.schemas import TenantCreate, WorkspaceCreate
from datasphere.tenants.service import TenantService


def test_tenant_and_workspace_management(test_settings: Settings) -> None:
    """TenantService should manage tenants, workspaces, and resource quotas."""
    db = DatabaseManager(test_settings)
    db.create_all()
    svc = TenantService()

    with db.session_scope() as session:
        seed_database(session)
        t = svc.create_tenant(
            session,
            TenantCreate(name="Acme Retail", slug="acme-retail", industry="Retail"),
        )
        assert len(svc.list_workspaces(session, t.id)) == 1

        ws = svc.create_workspace(
            session, t.id, WorkspaceCreate(name="Finance BI", slug="finance-bi")
        )
        assert ws.slug == "finance-bi"

        with pytest.raises(ConflictError):
            svc.create_workspace(
                session, t.id, WorkspaceCreate(name="Dup", slug="finance-bi")
            )

        usage = svc.get_quota_usage(session, t.id)
        assert usage["users_limit"] == 250


def test_audit_notification_and_admin_services(test_settings: Settings) -> None:
    """Audit, Notification, and Admin services should persist and query records cleanly."""
    db = DatabaseManager(test_settings)
    db.create_all()
    audit = AuditService()
    notif = NotificationService()
    admin = AdminService(test_settings)

    with db.session_scope() as session:
        seed = seed_database(session)
        tid = seed["tenant_id"]

        audit.record(
            session,
            tenant_id=tid,
            action=AuditAction.EXPORT,
            resource_type="report",
            resource_id="rep-1",
            actor_email="analyst@datasphere.local",
        )
        logs = audit.query_logs(session, tid, action="export")
        assert len(logs) == 1
        assert audit.summarize_by_action(session, tid)["export"] == 1

        n1 = notif.create(
            session,
            tenant_id=tid,
            title="KPI Alert",
            message="Revenue exceeded target",
            severity=NotificationSeverity.SUCCESS,
        )
        assert len(notif.list_notifications(session, tid, unread_only=True)) == 1
        notif.mark_read(session, tid, n1.id)
        assert len(notif.list_notifications(session, tid, unread_only=True)) == 0

        admin.set_setting(session, "ui.theme", {"mode": "enterprise-dark"}, "Default theme")
        assert admin.get_setting(session, "ui.theme") == {"mode": "enterprise-dark"}
        diag = admin.get_platform_diagnostics(session)
        assert diag["external_api_keys_required"] is False
        assert diag["counts"]["warehouse_facts"] == 360
