"""Tests for QueryBuilderService and DashboardService."""

from datasphere.bi import DashboardService, QueryBuilderService
from datasphere.core.config import Settings
from datasphere.database.seed import seed_database
from datasphere.database.session import DatabaseManager


def test_query_builder_and_saved_queries(test_settings: Settings) -> None:
    """QueryBuilderService should execute safe BI queries against warehouse and persist SavedQuery."""
    db = DatabaseManager(test_settings)
    db.create_all()
    qb = QueryBuilderService(dataset_service=None)

    with db.session_scope() as session:
        seed = seed_database(session)
        tid = seed["tenant_id"]

        spec = {
            "source": "warehouse:dw_fact_sales",
            "filters": [{"column": "customer_segment", "operator": "eq", "value": "Enterprise"}],
            "group_by": ["region"],
            "aggregations": {"revenue": "sum", "profit": "sum"},
            "sort_by": "revenue",
            "ascending": False,
            "limit": 10,
        }
        res = qb.execute_query(session, tid, spec)
        assert res["row_count"] == 4
        assert "revenue" in res["columns"]

        sq = qb.save_query(
            session,
            tenant_id=tid,
            workspace_id=seed["workspace_id"],
            name="Enterprise Revenue by Region",
            query_spec=spec,
        )
        assert len(qb.list_saved_queries(session, tid)) == 1
        assert qb.get_saved_query(session, tid, sq.id).name == "Enterprise Revenue by Region"


def test_dashboard_builder_crud(test_settings: Settings) -> None:
    """DashboardService should create custom dashboards and attach/remove widgets."""
    db = DatabaseManager(test_settings)
    db.create_all()
    svc = DashboardService()

    with db.session_scope() as session:
        seed = seed_database(session)
        tid = seed["tenant_id"]
        dash = svc.create_dashboard(
            session,
            tenant_id=tid,
            workspace_id=seed["workspace_id"],
            name="CFO Board",
        )
        widget = svc.add_widget(
            session,
            tenant_id=tid,
            dashboard_id=dash.id,
            title="EBITDA Margin",
            widget_type="kpi",
            chart_type="gauge",
        )
        assert widget.title == "EBITDA Margin"
        svc.delete_widget(session, tid, widget.id)
