"""Mocked Streamlit render tests for dashboard components and views."""

from unittest.mock import MagicMock, patch

from datasphere.core.config import Settings
from datasphere.dashboard.data_bridge import DashboardDataBridge


def test_render_executive_and_sales_views_with_mocked_streamlit(
    test_settings: Settings,
) -> None:
    """Executive and Sales/Finance views should render KPIs and Plotly charts without errors."""
    bridge = DashboardDataBridge(test_settings)
    ctx = bridge.get_default_context()
    tid = ctx["tenant_id"]

    mock_st = MagicMock()
    mock_st.columns.side_effect = lambda spec: [
        MagicMock() for _ in range(spec if isinstance(spec, int) else len(spec))
    ]
    mock_st.tabs.side_effect = lambda labels: [MagicMock() for _ in labels]

    with patch("datasphere.dashboard.components.kpi_cards.st", mock_st), patch(
        "datasphere.dashboard.views.executive.st", mock_st
    ), patch("datasphere.dashboard.views.sales_finance.st", mock_st), patch(
        "datasphere.dashboard.views.customers_marketing.st", mock_st
    ), patch(
        "datasphere.dashboard.views.inventory_employees.st", mock_st
    ):
        from datasphere.dashboard.views.customers_marketing import (
            render_customers_marketing_view,
        )
        from datasphere.dashboard.views.executive import render_executive_view
        from datasphere.dashboard.views.inventory_employees import (
            render_inventory_employees_view,
        )
        from datasphere.dashboard.views.sales_finance import render_sales_finance_view

        render_executive_view(bridge, tid)
        render_sales_finance_view(bridge, tid)
        render_customers_marketing_view()
        render_inventory_employees_view()

    assert mock_st.plotly_chart.call_count >= 6
