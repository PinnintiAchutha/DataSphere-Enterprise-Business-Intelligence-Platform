"""Executive Overview dashboard view."""

import pandas as pd
import streamlit as st

from datasphere.analytics import KpiAndPnlEngine, TimeSeriesAnalyzer
from datasphere.core.constants import ChartType
from datasphere.dashboard.components.kpi_cards import render_kpi_row
from datasphere.dashboard.data_bridge import DashboardDataBridge
from datasphere.dashboard.styles import render_page_banner
from datasphere.ml import ForecastingService
from datasphere.visualization import ChartBuilder


def render_executive_view(bridge: DashboardDataBridge, tenant_id: str) -> None:
    """Render the Enterprise Executive Overview dashboard."""
    st.markdown(
        render_page_banner(
            "Executive Command Center",
            "Real-time enterprise revenue, profitability, regional performance, and predictive outlook.",
        ),
        unsafe_allow_html=True,
    )

    summary = bridge.get_executive_metrics(tenant_id)
    df = bridge.get_sales_dataframe(tenant_id)

    render_kpi_row(
        [
            ("Total Revenue", f"${summary['total_revenue']:,.0f}", f"AOV ${summary['avg_order_value']:,.2f}"),
            ("Net Profit", f"${summary['net_profit']:,.0f}", f"Margin {summary['profit_margin_pct']:.1f}%"),
            ("Total Sales Orders", f"{summary['total_orders']:,}", f"{summary['total_units_sold']:,} units"),
            ("Active Customers", f"{summary['total_customers']:,}", "Multi-Region"),
        ]
    )

    if df.empty:
        st.info("No warehouse sales records found. Seed or ingest a dataset to populate charts.")
        return

    st.markdown("### Revenue & Forecasting")
    col1, col2 = st.columns([2, 1])

    with col1:
        monthly = TimeSeriesAnalyzer.aggregate_period(
            df, date_col="order_date", value_col="revenue", freq="ME"
        )
        fig = ChartBuilder.build_chart(
            monthly,
            chart_type=ChartType.AREA,
            x="period_label",
            y="value",
            title="Monthly Revenue Trend",
        )
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        by_region = (
            df.groupby("region", as_index=False)
            .agg(revenue=("revenue", "sum"))
            .sort_values("revenue", ascending=False)
        )
        fig_reg = ChartBuilder.build_chart(
            by_region,
            chart_type=ChartType.DONUT,
            x="region",
            y="revenue",
            title="Revenue Share by Region",
        )
        st.plotly_chart(fig_reg, use_container_width=True)

    col3, col4 = st.columns(2)
    with col3:
        by_prod = (
            df.groupby("product_name", as_index=False)
            .agg(revenue=("revenue", "sum"), profit=("profit", "sum"))
            .sort_values("revenue", ascending=False)
        )
        fig_prod = ChartBuilder.build_chart(
            by_prod,
            chart_type=ChartType.BAR,
            x="product_name",
            y="revenue",
            title="Top Product Performance",
        )
        st.plotly_chart(fig_prod, use_container_width=True)

    with col4:
        fc = ForecastingService.forecast_revenue_from_sales(df, horizon=6)
        fc_df = pd.DataFrame(fc["forecast"])
        fig_fc = ChartBuilder.build_chart(
            fc_df,
            chart_type=ChartType.LINE,
            x="label",
            y="predicted_value",
            title="6-Month Revenue Forecast (Local Ridge Model)",
        )
        st.plotly_chart(fig_fc, use_container_width=True)

    perf = KpiAndPnlEngine.business_performance_score(
        profit_margin_pct=summary["profit_margin_pct"],
        revenue_growth_pct=14.5,
        customer_retention_pct=89.0,
        data_quality_score=97.0,
    )
    st.success(
        f"Composite Business Performance Score: **{perf['composite_score']} / 100 (Grade {perf['grade']})**"
    )
