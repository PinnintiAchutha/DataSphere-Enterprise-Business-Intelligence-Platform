"""Reusable KPI cards, P&L tables, and scorecard components for Streamlit."""

from typing import Any

import streamlit as st

from datasphere.dashboard.styles import render_kpi_card_html


def render_kpi_row(metrics: list[tuple[str, str, str]]) -> None:
    """Render a horizontal row of styled KPI cards."""
    cols = st.columns(len(metrics))
    for col, (label, value, delta) in zip(cols, metrics, strict=True):
        with col:
            st.markdown(render_kpi_card_html(label, value, delta), unsafe_allow_html=True)


def render_pnl_table(pnl: dict[str, float]) -> None:
    """Render a formatted Profit & Loss financial summary table."""
    rows: list[dict[str, Any]] = [
        {"Line Item": "Gross Revenue", "Amount ($)": f"${pnl['gross_revenue']:,.2f}"},
        {"Line Item": "Discounts", "Amount ($)": f"-${pnl['discounts']:,.2f}"},
        {"Line Item": "Net Revenue", "Amount ($)": f"${pnl['net_revenue']:,.2f}"},
        {"Line Item": "Cost of Goods Sold (COGS)", "Amount ($)": f"-${pnl['cogs']:,.2f}"},
        {"Line Item": "Gross Profit", "Amount ($)": f"${pnl['gross_profit']:,.2f}"},
        {"Line Item": "Operating Expenses", "Amount ($)": f"-${pnl['operating_expenses']:,.2f}"},
        {"Line Item": "EBITDA", "Amount ($)": f"${pnl['ebitda']:,.2f}"},
        {"Line Item": "Estimated Taxes", "Amount ($)": f"-${pnl['taxes']:,.2f}"},
        {"Line Item": "Net Income", "Amount ($)": f"${pnl['net_income']:,.2f}"},
    ]
    st.table(rows)
