"""Tests for DashboardDataBridge and Streamlit styling helpers."""

from datasphere.core.config import Settings
from datasphere.dashboard.data_bridge import DashboardDataBridge
from datasphere.dashboard.styles import render_kpi_card_html, render_page_banner


def test_dashboard_data_bridge_and_styles(test_settings: Settings) -> None:
    """DashboardDataBridge should auto-initialize DB, seed data, and return live metrics."""
    bridge = DashboardDataBridge(test_settings)
    ctx = bridge.get_default_context()
    assert ctx["tenant_id"]
    assert ctx["workspace_id"]

    metrics = bridge.get_executive_metrics(ctx["tenant_id"])
    assert metrics["total_orders"] == 360
    assert metrics["total_revenue"] > 0

    df = bridge.get_sales_dataframe(ctx["tenant_id"])
    assert len(df) == 360

    banner = render_page_banner("Title", "Subtitle")
    assert "datasphere-header" in banner
    card = render_kpi_card_html("Revenue", "$100,000", "+12%")
    assert "kpi-card" in card
