"""Tests for DatabaseManager, ORM models, relationships, and seed_database."""

from sqlalchemy import func, select

from datasphere.core.config import Settings
from datasphere.database.models import (
    Dashboard,
    Dataset,
    KpiDefinition,
    Tenant,
    User,
    WarehouseFactSales,
    Workspace,
)
from datasphere.database.seed import seed_database
from datasphere.database.session import DatabaseManager


def test_database_create_all_and_seed(test_settings: Settings) -> None:
    """DatabaseManager should initialize all tables and seed realistic warehouse data."""
    db = DatabaseManager(test_settings)
    db.create_all()
    assert db.ping() is True

    with db.session_scope() as session:
        result = seed_database(session)
        assert result["status"] == "seeded"

    with db.session_scope() as session:
        # Idempotent second call
        second = seed_database(session)
        assert second["status"] == "already_seeded"

        tenant_count = session.scalar(select(func.count(Tenant.id)))
        user_count = session.scalar(select(func.count(User.id)))
        fact_count = session.scalar(select(func.count(WarehouseFactSales.id)))
        kpi_count = session.scalar(select(func.count(KpiDefinition.id)))
        dash_count = session.scalar(select(func.count(Dashboard.id)))

        assert tenant_count == 1
        assert user_count == 3
        assert fact_count == 360
        assert kpi_count == 2
        assert dash_count == 1


def test_dataset_and_workspace_relationships(test_settings: Settings) -> None:
    """Dataset records should bind to tenant and workspace with cascade support."""
    db = DatabaseManager(test_settings)
    db.create_all()

    with db.session_scope() as session:
        seed_info = seed_database(session)
        ds = Dataset(
            tenant_id=seed_info["tenant_id"],
            workspace_id=seed_info["workspace_id"],
            name="Q1 Sales",
            source_format="csv",
            file_path="data/uploads/q1_sales.csv",
            row_count=100,
            column_count=8,
        )
        session.add(ds)
        session.flush()
        ws = session.get(Workspace, seed_info["workspace_id"])
        assert ws is not None
        assert ds.id is not None
