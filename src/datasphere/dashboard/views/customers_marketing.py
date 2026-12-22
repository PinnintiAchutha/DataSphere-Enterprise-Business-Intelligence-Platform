"""Customer and Marketing Analytics dashboard view."""

import pandas as pd
import streamlit as st

from datasphere.core.constants import ChartType
from datasphere.dashboard.components.kpi_cards import render_kpi_row
from datasphere.dashboard.styles import render_page_banner
from datasphere.datasets.sample_generator import SampleDatasetGenerator
from datasphere.domain_analytics import CustomerAnalyticsService, MarketingAnalyticsService
from datasphere.visualization import ChartBuilder


def render_customers_marketing_view() -> None:
    """Render Customer Retention, Segmentation, and Marketing Attribution views."""
    st.markdown(
        render_page_banner(
            "Customer & Marketing Analytics",
            "Retention, lifetime value, churn risk, and multi-channel ROAS/CAC attribution.",
        ),
        unsafe_allow_html=True,
    )

    cust_df = SampleDatasetGenerator.generate_customers_dataset()
    mkt_df = SampleDatasetGenerator.generate_marketing_dataset()

    cust = CustomerAnalyticsService.analyze_retention_and_segments(cust_df)
    mkt = MarketingAnalyticsService.analyze(mkt_df)

    render_kpi_row(
        [
            ("Retention Rate", f"{cust['retention_rate_pct']:.1f}%", f"Churn {cust['churn_rate_pct']:.1f}%"),
            ("Avg Customer LTV", f"${cust['avg_ltv']:,.0f}", f"{cust['total_customers']} customers"),
            ("Marketing ROAS", f"{mkt['roas']:.2f}x", f"Spend ${mkt['total_spend']:,.0f}"),
            ("Avg CAC", f"${mkt['cac']:,.2f}", f"CTR {mkt['ctr_pct']:.2f}%"),
        ]
    )

    c1, c2 = st.columns(2)
    with c1:
        seg_df = pd.DataFrame(cust["segments"])
        st.plotly_chart(
            ChartBuilder.build_chart(seg_df, chart_type=ChartType.BAR, x="segment", y="avg_ltv", title="Average LTV by Segment"),
            use_container_width=True,
        )
    with c2:
        ch_df = pd.DataFrame(mkt["by_channel"])
        st.plotly_chart(
            ChartBuilder.build_chart(ch_df, chart_type=ChartType.BAR, x="channel", y="roas", title="ROAS by Marketing Channel"),
            use_container_width=True,
        )
