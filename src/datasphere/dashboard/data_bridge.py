"""Local data and service bridge powering the Streamlit BI Dashboard without external APIs."""

from typing import Any

import pandas as pd
from sqlalchemy import select

from datasphere.core.config import Settings, get_settings
from datasphere.database.models import Tenant, User, Workspace
from datasphere.database.seed import seed_database
from datasphere.database.session import DatabaseManager
from datasphere.etl.warehouse import WarehouseService


class DashboardDataBridge:
    """Provides initialized DB session access and cached warehouse queries for Streamlit views."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        self._db = DatabaseManager(self._settings)
        self._db.create_all()
        with self._db.session_scope() as session:
            seed_database(session)

    @property
    def db(self) -> DatabaseManager:
        """Return underlying DatabaseManager."""
        return self._db

    def get_default_context(self) -> dict[str, str]:
        """Return default tenant_id, workspace_id, and admin user_id."""
        with self._db.session_scope() as session:
            tenant = session.scalar(select(Tenant).limit(1))
            assert tenant is not None
            ws = session.scalar(
                select(Workspace).where(Workspace.tenant_id == tenant.id).limit(1)
            )
            user = session.scalar(
                select(User).where(User.tenant_id == tenant.id).limit(1)
            )
            return {
                "tenant_id": tenant.id,
                "tenant_name": tenant.name,
                "workspace_id": ws.id if ws else "",
                "user_id": user.id if user else "",
            }

    def get_executive_metrics(self, tenant_id: str) -> dict[str, Any]:
        """Fetch live executive KPIs from dw_fact_sales."""
        with self._db.session_scope() as session:
            return WarehouseService.get_executive_summary(session, tenant_id)

    def get_sales_dataframe(self, tenant_id: str) -> pd.DataFrame:
        """Load warehouse sales facts into a Pandas DataFrame."""
        with self._db.session_scope() as session:
            return WarehouseService.load_sales_dataframe(session, tenant_id)
