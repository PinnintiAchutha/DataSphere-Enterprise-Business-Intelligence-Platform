"""Machine Learning & Predictive Forecasting Lab view."""

import pandas as pd
import streamlit as st

from datasphere.analytics import StatisticalAnalyzer
from datasphere.core.constants import ChartType
from datasphere.dashboard.data_bridge import DashboardDataBridge
from datasphere.dashboard.styles import render_page_banner
from datasphere.datasets.sample_generator import SampleDatasetGenerator
from datasphere.ml import CustomerMLService, ForecastingService
from datasphere.visualization import ChartBuilder


def render_ml_lab_view(bridge: DashboardDataBridge, tenant_id: str) -> None:
    """Render local Scikit-learn Forecasting, Churn Prediction, Segmentation, and Regression."""
    st.markdown(
        render_page_banner(
            "Machine Learning & Forecasting Lab",
            "100% local Scikit-learn & SciPy predictive models — zero external API keys.",
        ),
        unsafe_allow_html=True,
    )

    tab1, tab2, tab3 = st.tabs(["Revenue Forecasting", "Churn & Segmentation", "Statistical Regression"])
    with tab1:
        horizon = st.slider("Forecast Horizon (Months)", 3, 12, 6)
        df = bridge.get_sales_dataframe(tenant_id)
        if not df.empty:
            fc = ForecastingService.forecast_revenue_from_sales(df, horizon=horizon)
            st.metric("Model RMSE", f"${fc['rmse']:,.2f}")
            fc_df = pd.DataFrame(fc["forecast"])
            st.plotly_chart(
                ChartBuilder.build_chart(fc_df, chart_type=ChartType.LINE, x="label", y="predicted_value", title="Projected Monthly Revenue"),
                use_container_width=True,
            )
            st.dataframe(fc_df, use_container_width=True)

    with tab2:
        cust_df = SampleDatasetGenerator.generate_customers_dataset()
        churn = CustomerMLService.train_and_predict_churn(cust_df)
        seg = CustomerMLService.segment_customers(cust_df, n_clusters=4)
        c1, c2 = st.columns(2)
        with c1:
            st.metric("Churn Model Accuracy", f"{churn['accuracy'] * 100:.1f}%")
            st.write("Feature Importances", churn["feature_importances"])
        with c2:
            st.metric("KMeans Silhouette Score", f"{seg['silhouette_score']:.3f}")
            st.dataframe(pd.DataFrame(seg["clusters"]), use_container_width=True)

    with tab3:
        sales_df = bridge.get_sales_dataframe(tenant_id)
        if not sales_df.empty:
            reg = StatisticalAnalyzer.linear_regression(sales_df, ["quantity", "unit_price"], "revenue")
            st.metric("OLS R² Score", f"{reg['r2_score']:.4f}")
            st.json(reg)
