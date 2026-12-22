"""Analytics, KPI, P&L, and Domain Analytics API router."""

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from datasphere.analytics import KpiAndPnlEngine, StatisticalAnalyzer, TimeSeriesAnalyzer
from datasphere.auth.dependencies import require_permission_dep
from datasphere.core.config import Settings, get_settings
from datasphere.core.constants import Permission
from datasphere.database.models import User
from datasphere.database.session import get_db_session
from datasphere.datasets.sample_generator import SampleDatasetGenerator
from datasphere.datasets.service import DatasetService
from datasphere.domain_analytics import (
    CustomerAnalyticsService,
    EmployeeAnalyticsService,
    FinancialAnalyticsService,
    InventoryAnalyticsService,
    MarketingAnalyticsService,
    SalesAnalyticsService,
)
from datasphere.etl.warehouse import WarehouseService

router = APIRouter(prefix="/analytics", tags=["Analytics & KPIs"])


class RegressionRequest(BaseModel):
    """Linear regression request."""

    dataset_id: str | None = None
    feature_cols: list[str]
    target_col: str


@router.get("/kpis")
def list_kpis(
    current_user: User = Depends(require_permission_dep(Permission.ANALYTICS_RUN)),
    session: Session = Depends(get_db_session),
) -> list[dict[str, Any]]:
    """Evaluate all enterprise KPIs for the current tenant."""
    return KpiAndPnlEngine.list_evaluated_kpis(session, current_user.tenant_id)


@router.get("/pnl")
def get_pnl_statement(
    current_user: User = Depends(require_permission_dep(Permission.ANALYTICS_RUN)),
    session: Session = Depends(get_db_session),
) -> dict[str, Any]:
    """Compute Profit & Loss statement from warehouse sales facts."""
    df = WarehouseService.load_sales_dataframe(session, current_user.tenant_id)
    return FinancialAnalyticsService.analyze(df)


@router.get("/sales")
def get_sales_analytics(
    current_user: User = Depends(require_permission_dep(Permission.ANALYTICS_RUN)),
    session: Session = Depends(get_db_session),
) -> dict[str, Any]:
    """Run Sales Analytics on warehouse sales facts."""
    df = WarehouseService.load_sales_dataframe(session, current_user.tenant_id)
    return SalesAnalyticsService.analyze(df)


@router.get("/domains/{domain}")
def get_domain_analytics(
    domain: str,
    _user: User = Depends(require_permission_dep(Permission.ANALYTICS_RUN)),
) -> dict[str, Any]:
    """Run domain-specific analytics for customers, inventory, employees, or marketing."""
    if domain == "customers":
        return CustomerAnalyticsService.analyze_retention_and_segments(
            SampleDatasetGenerator.generate_customers_dataset()
        )
    if domain == "inventory":
        return InventoryAnalyticsService.analyze(
            SampleDatasetGenerator.generate_inventory_dataset()
        )
    if domain == "employees":
        return EmployeeAnalyticsService.analyze(
            SampleDatasetGenerator.generate_employees_dataset()
        )
    if domain == "marketing":
        return MarketingAnalyticsService.analyze(
            SampleDatasetGenerator.generate_marketing_dataset()
        )
    return {"error": f"Unknown domain '{domain}'"}


@router.get("/statistics/warehouse")
def get_warehouse_statistics(
    current_user: User = Depends(require_permission_dep(Permission.ANALYTICS_RUN)),
    session: Session = Depends(get_db_session),
) -> dict[str, Any]:
    """Compute descriptive statistics and correlation matrix for warehouse sales."""
    df = WarehouseService.load_sales_dataframe(session, current_user.tenant_id)
    cols = ["quantity", "unit_price", "revenue", "cost", "profit"]
    return {
        "descriptive": StatisticalAnalyzer.descriptive_statistics(df, cols),
        "correlation": StatisticalAnalyzer.correlation_matrix(df, columns=cols),
    }


@router.post("/regression")
def run_regression(
    payload: RegressionRequest,
    current_user: User = Depends(require_permission_dep(Permission.ANALYTICS_RUN)),
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """Run OLS linear regression on a dataset or warehouse table."""
    if payload.dataset_id:
        df = DatasetService(settings).load_dataframe(
            session, current_user.tenant_id, payload.dataset_id
        )
    else:
        df = WarehouseService.load_sales_dataframe(session, current_user.tenant_id)
    return StatisticalAnalyzer.linear_regression(
        df, payload.feature_cols, payload.target_col
    )


@router.get("/anomalies/revenue")
def detect_revenue_anomalies(
    z_threshold: float = 2.0,
    current_user: User = Depends(require_permission_dep(Permission.ANALYTICS_RUN)),
    session: Session = Depends(get_db_session),
) -> dict[str, Any]:
    """Detect Z-score anomalies in monthly warehouse revenue."""
    df = WarehouseService.load_sales_dataframe(session, current_user.tenant_id)
    monthly = TimeSeriesAnalyzer.aggregate_period(
        df, date_col="order_date", value_col="revenue", freq="ME"
    )
    anomalies = TimeSeriesAnalyzer.detect_anomalies_zscore(
        monthly["value"], z_threshold=z_threshold
    )
    trend = TimeSeriesAnalyzer.trend_and_moving_average(monthly["value"])
    return {"trend": trend, "anomalies": anomalies}
