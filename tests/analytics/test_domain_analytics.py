"""Tests for all 6 enterprise domain analytics services."""

from datasphere.datasets.sample_generator import SampleDatasetGenerator
from datasphere.domain_analytics import (
    CustomerAnalyticsService,
    EmployeeAnalyticsService,
    FinancialAnalyticsService,
    InventoryAnalyticsService,
    MarketingAnalyticsService,
    SalesAnalyticsService,
)


def test_sales_finance_customer_analytics() -> None:
    """Sales, Financial, and Customer analytics should return accurate summaries."""
    sales_df = SampleDatasetGenerator.generate_sales_dataset(rows=60)
    sales_res = SalesAnalyticsService.analyze(sales_df)
    assert sales_res["summary"]["total_orders"] == 60
    assert len(sales_res["by_region"]) == 4

    fin_res = FinancialAnalyticsService.analyze(sales_df)
    assert fin_res["pnl"]["net_revenue"] > 0

    cust_df = SampleDatasetGenerator.generate_customers_dataset(rows=80)
    cust_res = CustomerAnalyticsService.analyze_retention_and_segments(cust_df)
    assert cust_res["total_customers"] == 80
    assert 0.0 <= cust_res["retention_rate_pct"] <= 100.0


def test_inventory_employee_marketing_analytics() -> None:
    """Inventory, Employee, and Marketing analytics should compute KPIs cleanly."""
    inv_df = SampleDatasetGenerator.generate_inventory_dataset(rows=40)
    inv_res = InventoryAnalyticsService.analyze(inv_df)
    assert inv_res["total_skus"] == 40
    assert inv_res["total_value"] > 0

    emp_df = SampleDatasetGenerator.generate_employees_dataset(rows=50)
    emp_res = EmployeeAnalyticsService.analyze(emp_df)
    assert emp_res["headcount"] == 50

    mkt_df = SampleDatasetGenerator.generate_marketing_dataset(rows=30)
    mkt_res = MarketingAnalyticsService.analyze(mkt_df)
    assert mkt_res["roas"] > 0
