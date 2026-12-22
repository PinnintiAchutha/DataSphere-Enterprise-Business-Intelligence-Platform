"""Custom Dashboard Builder service for managing dashboards and widgets."""

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from datasphere.core.exceptions import NotFoundError
from datasphere.database.models import Dashboard, DashboardWidget


class DashboardService:
    """Manages custom enterprise BI dashboards and widget layouts."""

    def list_dashboards(
        self, session: Session, tenant_id: str, workspace_id: str | None = None
    ) -> list[Dashboard]:
        """List dashboards for a tenant (optionally filtered by workspace)."""
        stmt = select(Dashboard).where(Dashboard.tenant_id == tenant_id)
        if workspace_id:
            stmt = stmt.where(Dashboard.workspace_id == workspace_id)
        return list(session.scalars(stmt.order_by(Dashboard.is_default.desc(), Dashboard.name)).all())

    def get_dashboard(self, session: Session, tenant_id: str, dashboard_id: str) -> Dashboard:
        """Fetch a tenant-scoped dashboard."""
        dash = session.scalar(
            select(Dashboard).where(Dashboard.id == dashboard_id, Dashboard.tenant_id == tenant_id)
        )
        if dash is None:
            raise NotFoundError(f"Dashboard '{dashboard_id}' not found.")
        return dash

    def create_dashboard(
        self,
        session: Session,
        *,
        tenant_id: str,
        workspace_id: str,
        name: str,
        description: str = "",
        owner_id: str | None = None,
        is_public: bool = False,
    ) -> Dashboard:
        """Create a new custom BI dashboard."""
        dash = Dashboard(
            tenant_id=tenant_id,
            workspace_id=workspace_id,
            owner_id=owner_id,
            name=name,
            description=description,
            is_public=is_public,
        )
        session.add(dash)
        session.flush()
        return dash

    def add_widget(
        self,
        session: Session,
        *,
        tenant_id: str,
        dashboard_id: str,
        title: str,
        widget_type: str,
        chart_type: str = "bar",
        dataset_id: str | None = None,
        config: dict[str, Any] | None = None,
        position_x: int = 0,
        position_y: int = 0,
        width: int = 6,
        height: int = 4,
    ) -> DashboardWidget:
        """Attach a chart, KPI, or table widget to a dashboard."""
        self.get_dashboard(session, tenant_id, dashboard_id)
        widget = DashboardWidget(
            tenant_id=tenant_id,
            dashboard_id=dashboard_id,
            title=title,
            widget_type=widget_type,
            chart_type=chart_type,
            dataset_id=dataset_id,
            config_json=config or {},
            position_x=position_x,
            position_y=position_y,
            width=width,
            height=height,
        )
        session.add(widget)
        session.flush()
        return widget

    def delete_widget(self, session: Session, tenant_id: str, widget_id: str) -> None:
        """Remove a widget from a dashboard."""
        widget = session.scalar(
            select(DashboardWidget).where(
                DashboardWidget.id == widget_id, DashboardWidget.tenant_id == tenant_id
            )
        )
        if widget is None:
            raise NotFoundError(f"Widget '{widget_id}' not found.")
        session.delete(widget)
        session.flush()
