"""Tests for ForecastingService and CustomerMLService."""

from datasphere.datasets.sample_generator import SampleDatasetGenerator
from datasphere.ml import CustomerMLService, ForecastingService


def test_revenue_and_inventory_forecasting() -> None:
    """ForecastingService should project future revenue and inventory stockout risk."""
    sales_df = SampleDatasetGenerator.generate_sales_dataset(rows=240, seed=42)
    rev_fc = ForecastingService.forecast_revenue_from_sales(sales_df, horizon=4)
    assert len(rev_fc["forecast"]) == 4
    assert rev_fc["forecast"][0]["upper_bound"] >= rev_fc["forecast"][0]["predicted_value"]

    inv_df = SampleDatasetGenerator.generate_inventory_dataset(rows=25, seed=42)
    inv_fc = ForecastingService.forecast_inventory_reorder(inv_df, forecast_days=30)
    assert len(inv_fc) == 25


def test_churn_segmentation_and_anomalies() -> None:
    """CustomerMLService should train churn classifier, segment customers, and detect anomalies."""
    cust_df = SampleDatasetGenerator.generate_customers_dataset(rows=160, seed=42)
    churn_res = CustomerMLService.train_and_predict_churn(cust_df)
    assert churn_res["accuracy"] >= 0.5
    assert "tenure_months" in churn_res["feature_importances"]

    seg_res = CustomerMLService.segment_customers(cust_df, n_clusters=4)
    assert len(seg_res["clusters"]) == 4

    anom_res = CustomerMLService.detect_multivariate_anomalies(
        cust_df, ["monthly_spend", "support_tickets"]
    )
    assert anom_res["total_evaluated"] == 160
