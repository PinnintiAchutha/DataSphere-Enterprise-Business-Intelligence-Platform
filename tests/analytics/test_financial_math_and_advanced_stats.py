"""Tests for FinancialMathEngine and AdvancedStatsEngine."""

from datasphere.analytics.advanced_stats import AdvancedStatsEngine
from datasphere.analytics.financial_math import FinancialMathEngine
from datasphere.datasets.sample_generator import SampleDatasetGenerator


def test_financial_math_engine() -> None:
    """NPV, IRR, break-even, SaaS unit economics, and cohort retention should calculate accurately."""
    npv = FinancialMathEngine.net_present_value(0.10, [-100000, 40000, 45000, 50000])
    assert npv > 10000

    irr = FinancialMathEngine.internal_rate_of_return([-100000, 40000, 45000, 50000])
    assert irr > 15.0

    be = FinancialMathEngine.break_even_analysis(50000, 100, 60)
    assert be["break_even_units"] == 1250.0

    econ = FinancialMathEngine.saas_unit_economics(
        arpu_monthly=500.0,
        gross_margin_pct=80.0,
        monthly_churn_pct=2.0,
        cac=4000.0,
        revenue_growth_pct=30.0,
        ebitda_margin_pct=15.0,
    )
    assert econ["ltv"] == 20000.0
    assert econ["ltv_cac_ratio"] == 5.0
    assert econ["passes_rule_of_40"] is True

    sales = SampleDatasetGenerator.generate_sales_dataset(rows=120)
    cohorts = FinancialMathEngine.cohort_retention_matrix(sales)
    assert len(cohorts["cohorts"]) >= 3


def test_advanced_stats_engine() -> None:
    """ANOVA, Chi-Square, Holt smoothing, and PCA should execute cleanly."""
    sales = SampleDatasetGenerator.generate_sales_dataset(rows=120)
    anova = AdvancedStatsEngine.one_way_anova(sales, "region", "revenue")
    assert anova["num_groups"] == 4

    chi2 = AdvancedStatsEngine.chi_square_independence(sales, "region", "category")
    assert chi2["degrees_of_freedom"] > 0

    holt = AdvancedStatsEngine.holt_exponential_smoothing([100, 115, 130, 145, 160], horizon=4)
    assert len(holt["forecast"]) == 4
    assert holt["forecast"][0] > 160

    pca = AdvancedStatsEngine.principal_component_analysis(
        sales, ["quantity", "unit_price", "revenue", "profit"], n_components=2
    )
    assert pca["cumulative_variance_pct"] > 70.0
