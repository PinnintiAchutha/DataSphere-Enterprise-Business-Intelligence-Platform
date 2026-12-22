"""ETL Pipeline Management and Data Warehouse API router."""

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from datasphere.auth.dependencies import require_permission_dep
from datasphere.core.config import Settings, get_settings
from datasphere.core.constants import Permission
from datasphere.database.models import User
from datasphere.database.session import get_db_session
from datasphere.datasets.service import DatasetService
from datasphere.etl.pipeline import EtlPipelineService
from datasphere.etl.warehouse import WarehouseService

router = APIRouter(prefix="/etl", tags=["ETL & Data Warehouse"])


class PipelineCreateRequest(BaseModel):
    """Create ETL pipeline request."""

    workspace_id: str
    name: str
    target_table: str = "dw_fact_sales"
    source_dataset_id: str | None = None
    steps: list[dict[str, Any]] = []
    description: str = ""
    schedule_cron: str = ""


class OlapRollupRequest(BaseModel):
    """OLAP cube rollup request."""

    dimensions: list[str] = ["region"]
    filters: dict[str, Any] | None = None


@router.get("/pipelines")
def list_pipelines(
    current_user: User = Depends(require_permission_dep(Permission.ETL_READ)),
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> list[dict[str, Any]]:
    """List all ETL pipelines for the tenant."""
    pipes = EtlPipelineService(DatasetService(settings)).list_pipelines(
        session, current_user.tenant_id
    )
    return [
        {
            "id": p.id,
            "name": p.name,
            "target_table": p.target_table,
            "last_status": p.last_status,
            "is_active": p.is_active,
        }
        for p in pipes
    ]


@router.post("/pipelines", status_code=201)
def create_pipeline(
    payload: PipelineCreateRequest,
    current_user: User = Depends(require_permission_dep(Permission.ETL_WRITE)),
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """Create a new ETL pipeline."""
    p = EtlPipelineService(DatasetService(settings)).create_pipeline(
        session,
        tenant_id=current_user.tenant_id,
        workspace_id=payload.workspace_id,
        name=payload.name,
        target_table=payload.target_table,
        source_dataset_id=payload.source_dataset_id,
        steps=payload.steps,
        description=payload.description,
        schedule_cron=payload.schedule_cron,
    )
    return {"id": p.id, "name": p.name, "last_status": p.last_status}


@router.post("/pipelines/{pipeline_id}/run")
def run_pipeline(
    pipeline_id: str,
    current_user: User = Depends(require_permission_dep(Permission.ETL_EXECUTE)),
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """Execute an ETL pipeline and return run summary."""
    run = EtlPipelineService(DatasetService(settings)).run_pipeline(
        session, current_user.tenant_id, pipeline_id
    )
    return {
        "run_id": run.id,
        "status": run.status,
        "rows_extracted": run.rows_extracted,
        "rows_transformed": run.rows_transformed,
        "rows_loaded": run.rows_loaded,
        "duration_ms": run.duration_ms,
    }


@router.get("/warehouse/summary")
def warehouse_executive_summary(
    current_user: User = Depends(require_permission_dep(Permission.ANALYTICS_RUN)),
    session: Session = Depends(get_db_session),
) -> dict[str, Any]:
    """Return live executive KPIs computed from dw_fact_sales."""
    return WarehouseService.get_executive_summary(session, current_user.tenant_id)


@router.post("/warehouse/olap")
def warehouse_olap_rollup(
    payload: OlapRollupRequest,
    current_user: User = Depends(require_permission_dep(Permission.ANALYTICS_RUN)),
    session: Session = Depends(get_db_session),
) -> list[dict[str, Any]]:
    """Perform OLAP rollup across warehouse star-schema dimensions."""
    return WarehouseService.olap_rollup(
        session,
        current_user.tenant_id,
        dimensions=payload.dimensions,
        filters=payload.filters,
    )
