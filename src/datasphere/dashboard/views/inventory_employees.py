"""Inventory and Workforce Analytics dashboard view."""

import pandas as pd
import streamlit as st

from datasphere.core.constants import ChartType
from datasphere.dashboard.components.kpi_cards import render_kpi_row
from datasphere.dashboard.styles import render_page_banner
from datasphere.datasets.sample_generator import SampleDatasetGenerator
from datasphere.domain_analytics import EmployeeAnalyticsService, InventoryAnalyticsService
from datasphere.visualization import ChartBuilder


def render_inventory_employees_view() -> None:
    """Render Inventory Statistics and Workforce Analytics."""
    st.markdown(
        render_page_banner(
            "Inventory & Workforce Operations",
            "SKU valuation, stockout alerts, headcount distribution, and attrition analytics.",
        ),
        unsafe_allow_html=True,
    )

    inv_df = SampleDatasetGenerator.generate_inventory_dataset()
    emp_df = SampleDatasetGenerator.generate_employees_dataset()

    inv = InventoryAnalyticsService.analyze(inv_df)
    emp = EmployeeAnalyticsService.analyze(emp_df)

    render_kpi_row(
        [
            ("Inventory Valuation", f"${inv['total_value']:,.0f}", f"{inv['total_skus']} SKUs"),
            ("Low Stock Alerts", f"{inv['low_stock_count']}", "Below reorder point"),
            ("Total Headcount", f"{emp['headcount']}", f"Avg Perf {emp['avg_performance']:.2f}/5"),
            ("Attrition Rate", f"{emp['attrition_rate_pct']:.1f}%", f"Avg Salary ${emp['avg_salary']:,.0f}"),
        ]
    )

    c1, c2 = st.columns(2)
    with c1:
        wh_df = pd.DataFrame(inv["by_warehouse"])
        st.plotly_chart(
            ChartBuilder.build_chart(wh_df, chart_type=ChartType.BAR, x="warehouse", y="total_value", title="Inventory Value by Warehouse"),
            use_container_width=True,
        )
    with c2:
        dept_df = pd.DataFrame(emp["by_department"])
        st.plotly_chart(
            ChartBuilder.build_chart(dept_df, chart_type=ChartType.BAR, x="department", y="headcount", title="Headcount by Department"),
            use_container_width=True,
        )

    st.markdown("### Low-Stock Reorder Watchlist")
    st.dataframe(pd.DataFrame(inv["low_stock_skus"]), use_container_width=True)
