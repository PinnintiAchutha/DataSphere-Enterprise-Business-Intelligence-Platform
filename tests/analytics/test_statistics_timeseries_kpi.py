"""Tests for StatisticalAnalyzer, TimeSeriesAnalyzer, and KpiAndPnlEngine."""

import pandas as pd

from datasphere.analytics.kpi_pnl import KpiAndPnlEngine
from datasphere.analytics.statistics import StatisticalAnalyzer
from datasphere.analytics.timeseries import TimeSeriesAnalyzer
from datasphere.core.config import Settings
from datasphere.database.seed import seed_database
from datasphere.database.session import DatabaseManager
from datasphere.datasets.sample_generator import SampleDatasetGenerator


def test_statistical_analyzer_and_regression() -> None:
    """StatisticalAnalyzer should compute descriptive stats, correlation, t-test, and OLS regression."""
    df = SampleDatasetGenerator.generate_sales_dataset(rows=60, seed=11)
    desc = StatisticalAnalyzer.descriptive_statistics(df, ["revenue", "profit"])
    assert "revenue" in desc and desc["revenue"]["count"] == 60.0

    corr = StatisticalAnalyzer.correlation_matrix(df, columns=["quantity", "revenue", "profit"])
    assert corr["revenue"]["profit"] > 0.9

    ttest = StatisticalAnalyzer.two_sample_ttest(
        df[df["region"] == "North America"]["revenue"],
        df[df["region"] == "Europe"]["revenue"],
    )
    assert "p_value" in ttest

    reg = StatisticalAnalyzer.linear_regression(df, ["quantity", "unit_price"], "revenue")
    assert reg["r2_score"] > 0.85


def test_timeseries_and_anomaly_detection() -> None:
    """TimeSeriesAnalyzer should resample periods, compute trends, and flag Z-score spikes."""
    df = SampleDatasetGenerator.generate_sales_dataset(rows=120, seed=5)
    monthly = TimeSeriesAnalyzer.aggregate_period(df, date_col="order_date", value_col="revenue", freq="ME")
    assert len(monthly) >= 3

    trend = TimeSeriesAnalyzer.trend_and_moving_average([100, 110, 120, 135, 140], window=3)
    assert trend["direction"] == "upward"

    anomalies = TimeSeriesAnalyzer.detect_anomalies_zscore(
        [100, 102, 98, 101, 99, 100, 101, 99, 100, 500], z_threshold=2.0
    )
    assert len(anomalies) == 1
    assert anomalies[0]["direction"] == "spike"

    pop = TimeSeriesAnalyzer.period_over_period(1250.0, 1000.0)
    assert pop["pct_change"] == 25.0


def test_kpi_and_pnl_engine(test_settings: Settings) -> None:
    """KpiAndPnlEngine should evaluate DB KPIs, compute P&L, and score business performance."""
    db = DatabaseManager(test_settings)
    db.create_all()
    with db.session_scope() as session:
        seed = seed_database(session)
        kpis = KpiAndPnlEngine.list_evaluated_kpis(session, seed["tenant_id"])
        assert len(kpis) == 2

    df = SampleDatasetGenerator.generate_sales_dataset(rows=50)
    pnl = KpiAndPnlEngine.compute_pnl_statement(df, discount_col="discount")
    assert pnl["net_revenue"] > 0
    assert pnl["net_income"] > 0

    score = KpiAndPnlEngine.business_performance_score(
        profit_margin_pct=65.0,
        revenue_growth_pct=18.0,
        customer_retention_pct=91.0,
        data_quality_score=96.0,
    )
    assert score["grade"] == "A"
