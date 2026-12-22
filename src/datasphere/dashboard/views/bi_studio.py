"""Interactive BI Query Builder and 13-Type Chart Builder view."""

import pandas as pd
import streamlit as st

from datasphere.bi import QueryBuilderService
from datasphere.core.constants import ChartType
from datasphere.dashboard.data_bridge import DashboardDataBridge
from datasphere.dashboard.styles import render_page_banner
from datasphere.visualization import ChartBuilder


def render_bi_studio_view(bridge: DashboardDataBridge, tenant_id: str) -> None:
    """Render Interactive BI Query Builder and Chart Builder."""
    st.markdown(
        render_page_banner(
            "BI Query & Chart Builder",
            "Build custom aggregations, filter warehouse facts, and render 13 interactive Plotly chart types.",
        ),
        unsafe_allow_html=True,
    )

    col1, col2, col3 = st.columns(3)
    with col1:
        dim = st.selectbox("Dimension", ["region", "category", "customer_segment", "channel", "product_name"])
    with col2:
        metric = st.selectbox("Metric", ["revenue", "profit", "cost", "quantity"])
    with col3:
        agg_fn = st.selectbox("Aggregation", ["sum", "mean", "count", "max"])

    chart_type = st.selectbox("Chart Type", [c.value for c in ChartType])

    with bridge.db.session_scope() as session:
        res = QueryBuilderService().execute_query(
            session,
            tenant_id,
            {
                "source": "warehouse:dw_fact_sales",
                "group_by": [dim],
                "aggregations": {metric: agg_fn},
                "sort_by": metric,
                "ascending": False,
            },
        )
    df = pd.DataFrame(res["rows"])
    if not df.empty:
        fig = ChartBuilder.build_chart(
            df,
            chart_type=ChartType(chart_type),
            x=dim,
            y=metric,
            title=f"{agg_fn.upper()}({metric}) by {dim}",
        )
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(df, use_container_width=True)
