"""Sales and Financial Analytics dashboard view."""

import pandas as pd
import streamlit as st

from datasphere.core.constants import ChartType
from datasphere.dashboard.components.kpi_cards import render_kpi_row, render_pnl_table
from datasphere.dashboard.data_bridge import DashboardDataBridge
from datasphere.dashboard.styles import render_page_banner
from datasphere.domain_analytics import FinancialAnalyticsService, SalesAnalyticsService
from datasphere.visualization import ChartBuilder


def render_sales_finance_view(bridge: DashboardDataBridge, tenant_id: str) -> None:
    """Render Sales Performance and Financial P&L Analytics."""
    st.markdown(
        render_page_banner(
            "Sales & Financial Intelligence",
            "Granular product, regional, channel, and Profit & Loss performance analysis.",
        ),
        unsafe_allow_html=True,
    )

    df = bridge.get_sales_dataframe(tenant_id)
    if df.empty:
        st.warning("No sales data available.")
        return

    sales = SalesAnalyticsService.analyze(df)
    fin = FinancialAnalyticsService.analyze(df)
    pnl = fin["pnl"]

    render_kpi_row(
        [
            ("Net Revenue", f"${pnl['net_revenue']:,.0f}", ""),
            ("Gross Profit", f"${pnl['gross_profit']:,.0f}", f"{pnl['gross_margin_pct']}% Gross Margin"),
            ("EBITDA", f"${pnl['ebitda']:,.0f}", ""),
            ("Net Income", f"${pnl['net_income']:,.0f}", f"{pnl['net_margin_pct']}% Net Margin"),
        ]
    )

    tab1, tab2, tab3 = st.tabs(["Sales Breakdown", "Profit & Loss Statement", "Category Profitability"])
    with tab1:
        reg_df = pd.DataFrame(sales["by_region"])
        st.plotly_chart(
            ChartBuilder.build_chart(reg_df, chart_type=ChartType.BAR, x="region", y="revenue", title="Sales by Region"),
            use_container_width=True,
        )
        st.dataframe(pd.DataFrame(sales["by_product"]), use_container_width=True)
    with tab2:
        render_pnl_table(pnl)
    with tab3:
        cat_df = pd.DataFrame(fin["by_category"])
        st.plotly_chart(
            ChartBuilder.build_chart(cat_df, chart_type=ChartType.BAR, x="category", y="profit", title="Profit by Category"),
            use_container_width=True,
        )
