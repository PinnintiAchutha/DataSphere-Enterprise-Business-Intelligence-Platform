"""System administration, application settings, and diagnostics service."""

import platform
import sys
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from datasphere.core.config import Settings, get_settings
from datasphere.database.models import (
    AuditLog,
    Dashboard,
    Dataset,
    EtlPipeline,
    SystemSetting,
    Tenant,
    User,
    WarehouseFactSales,
)


class AdminService:
    """Provides system diagnostics, settings persistence, and platform metrics."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()

    def get_setting(self, session: Session, key: str) -> dict[str, Any] | None:
        """Retrieve a persisted system setting by key."""
        row = session.scalar(select(SystemSetting).where(SystemSetting.key == key))
        return row.value_json if row is not None else None

    def set_setting(
        self,
        session: Session,
        key: str,
        value: dict[str, Any],
        description: str = "",
    ) -> SystemSetting:
        """Create or update a system setting."""
        row = session.scalar(select(SystemSetting).where(SystemSetting.key == key))
        if row is None:
            row = SystemSetting(key=key, value_json=value, description=description)
            session.add(row)
        else:
            row.value_json = value
            if description:
                row.description = description
        session.flush()
        return row

    def list_settings(self, session: Session) -> list[SystemSetting]:
        """Return all persisted system settings."""
        return list(session.scalars(select(SystemSetting).order_by(SystemSetting.key)).all())

    def get_platform_diagnostics(self, session: Session) -> dict[str, Any]:
        """Return comprehensive local runtime and database statistics."""
        return {
            "application": self._settings.app_name,
            "version": self._settings.app_version,
            "environment": self._settings.app_env,
            "python_version": sys.version.split()[0],
            "platform": platform.platform(),
            "database_backend": "sqlite" if self._settings.is_sqlite else "postgresql",
            "external_api_keys_required": False,
            "counts": {
                "tenants": int(session.scalar(select(func.count(Tenant.id))) or 0),
                "users": int(session.scalar(select(func.count(User.id))) or 0),
                "datasets": int(session.scalar(select(func.count(Dataset.id))) or 0),
                "dashboards": int(session.scalar(select(func.count(Dashboard.id))) or 0),
                "etl_pipelines": int(session.scalar(select(func.count(EtlPipeline.id))) or 0),
                "warehouse_facts": int(session.scalar(select(func.count(WarehouseFactSales.id))) or 0),
                "audit_logs": int(session.scalar(select(func.count(AuditLog.id))) or 0),
            },
        }
