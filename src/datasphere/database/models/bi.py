"""ORM models for BI dashboards, KPIs, queries, reports, audit logs, and settings."""

from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from datasphere.database.base import Base, TenantScopedMixin, TimestampMixin, UUIDPrimaryKeyMixin


class Dashboard(Base, UUIDPrimaryKeyMixin, TimestampMixin, TenantScopedMixin):
    """Custom or system-provided BI dashboard."""

    __tablename__ = "dashboards"

    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    owner_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    layout_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_public: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    widgets: Mapped[list["DashboardWidget"]] = relationship(
        back_populates="dashboard", cascade="all, delete-orphan"
    )


class DashboardWidget(Base, UUIDPrimaryKeyMixin, TimestampMixin, TenantScopedMixin):
    """Individual chart, KPI card, or table widget on a dashboard."""

    __tablename__ = "dashboard_widgets"

    dashboard_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("dashboards.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    widget_type: Mapped[str] = mapped_column(String(50), nullable=False)
    chart_type: Mapped[str] = mapped_column(String(50), default="bar", nullable=False)
    dataset_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    config_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    position_x: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    position_y: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    width: Mapped[int] = mapped_column(Integer, default=6, nullable=False)
    height: Mapped[int] = mapped_column(Integer, default=4, nullable=False)

    dashboard: Mapped["Dashboard"] = relationship(back_populates="widgets")


class SavedQuery(Base, UUIDPrimaryKeyMixin, TimestampMixin, TenantScopedMixin):
    """Saved BI Query Builder definition."""

    __tablename__ = "saved_queries"

    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    dataset_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    query_spec_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_by: Mapped[str | None] = mapped_column(String(36), nullable=True)


class KpiDefinition(Base, UUIDPrimaryKeyMixin, TimestampMixin, TenantScopedMixin):
    """Enterprise KPI target and threshold definition."""

    __tablename__ = "kpi_definitions"

    name: Mapped[str] = mapped_column(String(150), nullable=False)
    metric_key: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(80), default="Executive", nullable=False)
    unit: Mapped[str] = mapped_column(String(30), default="USD", nullable=False)
    target_value: Mapped[float] = mapped_column(Float, nullable=False)
    warning_threshold: Mapped[float] = mapped_column(Float, nullable=False)
    critical_threshold: Mapped[float] = mapped_column(Float, nullable=False)
    direction: Mapped[str] = mapped_column(String(20), default="higher_better", nullable=False)
    current_value: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)


class ReportDefinition(Base, UUIDPrimaryKeyMixin, TimestampMixin, TenantScopedMixin):
    """Generated or template report artifact."""

    __tablename__ = "report_definitions"

    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    report_type: Mapped[str] = mapped_column(String(60), default="executive_summary", nullable=False)
    export_format: Mapped[str] = mapped_column(String(20), default="pdf", nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    parameters_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_by: Mapped[str | None] = mapped_column(String(36), nullable=True)


class ScheduledReport(Base, UUIDPrimaryKeyMixin, TimestampMixin, TenantScopedMixin):
    """Recurring scheduled report configuration."""

    __tablename__ = "scheduled_reports"

    report_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("report_definitions.id", ondelete="CASCADE"), nullable=False
    )
    cron_expression: Mapped[str] = mapped_column(String(64), default="0 8 * * 1", nullable=False)
    recipients_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AuditLog(Base, UUIDPrimaryKeyMixin, TimestampMixin, TenantScopedMixin):
    """Immutable security and compliance audit trail."""

    __tablename__ = "audit_logs"

    actor_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    actor_email: Mapped[str] = mapped_column(String(255), default="system", nullable=False)
    action: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    resource_type: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    resource_id: Mapped[str] = mapped_column(String(100), default="", nullable=False)
    ip_address: Mapped[str] = mapped_column(String(64), default="127.0.0.1", nullable=False)
    details_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)


class Notification(Base, UUIDPrimaryKeyMixin, TimestampMixin, TenantScopedMixin):
    """In-app user/system notification."""

    __tablename__ = "notifications"

    user_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(String(20), default="info", nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)


class SystemSetting(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Key-value application setting persisted in DB."""

    __tablename__ = "system_settings"

    key: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    value_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
