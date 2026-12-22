"""Machine Learning, BI Query Builder, Custom Dashboards, and Reporting API router."""

from typing import Any

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from datasphere.auth.dependencies import require_permission_dep
from datasphere.bi import DashboardService, QueryBuilderService
from datasphere.core.config import Settings, get_settings
from datasphere.core.constants import Permission, ReportFormat
from datasphere.database.models import User
from datasphere.database.session import get_db_session
from datasphere.datasets.sample_generator import SampleDatasetGenerator
from datasphere.datasets.service import DatasetService
from datasphere.etl.warehouse import WarehouseService
from datasphere.ml import CustomerMLService, ForecastingService
from datasphere.reporting import ReportingService

ml_router = APIRouter(prefix="/ml", tags=["Machine Learning & Forecasting"])
bi_router = APIRouter(prefix="/bi", tags=["BI Query & Dashboard Builder"])
reports_router = APIRouter(prefix="/reports", tags=["Reporting & Schedules"])


class QueryExecuteRequest(BaseModel):
    """BI Query Builder execution payload."""

    spec: dict[str, Any]


class DashboardCreateRequest(BaseModel):
    """Create custom BI dashboard."""

    workspace_id: str
    name: str
    description: str = ""
    is_public: bool = False


class WidgetCreateRequest(BaseModel):
    """Add widget to a dashboard."""

    title: str
    widget_type: str = "chart"
    chart_type: str = "bar"
    dataset_id: str | None = None
    config: dict[str, Any] = {}


class ReportGenerateRequest(BaseModel):
    """Generate downloadable executive report."""

    workspace_id: str
    name: str = "Executive Summary"
    export_format: ReportFormat = ReportFormat.PDF


@ml_router.get("/forecast/revenue")
def forecast_revenue(
    horizon: int = 6,
    current_user: User = Depends(require_permission_dep(Permission.ML_PREDICT)),
    session: Session = Depends(get_db_session),
) -> dict[str, Any]:
    """Forecast future monthly revenue using local Ridge seasonal-trend model."""
    df = WarehouseService.load_sales_dataframe(session, current_user.tenant_id)
    return ForecastingService.forecast_revenue_from_sales(df, horizon=horizon)


@ml_router.get("/churn")
def predict_churn(
    _user: User = Depends(require_permission_dep(Permission.ML_PREDICT)),
) -> dict[str, Any]:
    """Train & evaluate local RandomForest churn classifier."""
    df = SampleDatasetGenerator.generate_customers_dataset()
    return CustomerMLService.train_and_predict_churn(df)


@ml_router.get("/segmentation")
def segment_customers(
    n_clusters: int = 4,
    _user: User = Depends(require_permission_dep(Permission.ML_PREDICT)),
) -> dict[str, Any]:
    """Run local KMeans customer segmentation."""
    df = SampleDatasetGenerator.generate_customers_dataset()
    return CustomerMLService.segment_customers(df, n_clusters=n_clusters)


@bi_router.post("/query")
def execute_bi_query(
    payload: QueryExecuteRequest,
    current_user: User = Depends(require_permission_dep(Permission.ANALYTICS_RUN)),
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """Execute a declarative BI query against warehouse or uploaded datasets."""
    return QueryBuilderService(DatasetService(settings)).execute_query(
        session, current_user.tenant_id, payload.spec
    )


@bi_router.get("/dashboards")
def list_dashboards(
    current_user: User = Depends(require_permission_dep(Permission.DASHBOARDS_READ)),
    session: Session = Depends(get_db_session),
) -> list[dict[str, Any]]:
    """List dashboards in current tenant."""
    dashes = DashboardService().list_dashboards(session, current_user.tenant_id)
    return [
        {
            "id": d.id,
            "name": d.name,
            "description": d.description,
            "is_default": d.is_default,
            "is_public": d.is_public,
        }
        for d in dashes
    ]


@bi_router.post("/dashboards", status_code=201)
def create_dashboard(
    payload: DashboardCreateRequest,
    current_user: User = Depends(require_permission_dep(Permission.DASHBOARDS_WRITE)),
    session: Session = Depends(get_db_session),
) -> dict[str, Any]:
    """Create a custom dashboard."""
    d = DashboardService().create_dashboard(
        session,
        tenant_id=current_user.tenant_id,
        workspace_id=payload.workspace_id,
        name=payload.name,
        description=payload.description,
        owner_id=current_user.id,
        is_public=payload.is_public,
    )
    return {"id": d.id, "name": d.name}


@bi_router.post("/dashboards/{dashboard_id}/widgets", status_code=201)
def add_dashboard_widget(
    dashboard_id: str,
    payload: WidgetCreateRequest,
    current_user: User = Depends(require_permission_dep(Permission.DASHBOARDS_WRITE)),
    session: Session = Depends(get_db_session),
) -> dict[str, Any]:
    """Attach a widget to a custom dashboard."""
    w = DashboardService().add_widget(
        session,
        tenant_id=current_user.tenant_id,
        dashboard_id=dashboard_id,
        title=payload.title,
        widget_type=payload.widget_type,
        chart_type=payload.chart_type,
        dataset_id=payload.dataset_id,
        config=payload.config,
    )
    return {"id": w.id, "title": w.title, "chart_type": w.chart_type}


@reports_router.post("/generate", status_code=201)
def generate_report(
    payload: ReportGenerateRequest,
    current_user: User = Depends(require_permission_dep(Permission.REPORTS_GENERATE)),
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """Generate a PDF, Excel, CSV, JSON, or HTML executive report."""
    rep = ReportingService(settings).generate_executive_report(
        session,
        tenant_id=current_user.tenant_id,
        workspace_id=payload.workspace_id,
        name=payload.name,
        export_format=payload.export_format,
        created_by=current_user.id,
    )
    return {
        "id": rep.id,
        "name": rep.name,
        "export_format": rep.export_format,
        "file_path": rep.file_path,
    }


@reports_router.get("")
def list_reports(
    current_user: User = Depends(require_permission_dep(Permission.REPORTS_READ)),
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> list[dict[str, Any]]:
    """List generated reports for current tenant."""
    reps = ReportingService(settings).list_reports(session, current_user.tenant_id)
    return [
        {
            "id": r.id,
            "name": r.name,
            "export_format": r.export_format,
            "created_at": r.created_at.isoformat(),
        }
        for r in reps
    ]


@reports_router.get("/{report_id}/download")
def download_report(
    report_id: str,
    current_user: User = Depends(require_permission_dep(Permission.REPORTS_READ)),
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> FileResponse:
    """Download a generated report file."""
    reps = ReportingService(settings).list_reports(session, current_user.tenant_id)
    match = next((r for r in reps if r.id == report_id), None)
    if match is None:
        from datasphere.core.exceptions import NotFoundError

        raise NotFoundError(f"Report '{report_id}' not found.")
    return FileResponse(path=match.file_path, filename=f"{match.name}.{match.export_format}")
