"""Datasets, Data Processing, Quality, and Governance API router."""

from typing import Any

from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from datasphere.auth.dependencies import require_permission_dep
from datasphere.core.config import Settings, get_settings
from datasphere.core.constants import DatasetFormat, Permission
from datasphere.database.models import User
from datasphere.database.session import get_db_session
from datasphere.datasets.schemas import DatasetOut, DatasetPreviewResponse, DatasetVersionOut
from datasphere.datasets.service import DatasetService
from datasphere.processing.cleaning import DataCleaner
from datasphere.quality.governance import GovernanceService
from datasphere.quality.profiler import DataQualityMonitor
from datasphere.quality.validator import DataValidationEngine

router = APIRouter(prefix="/datasets", tags=["Datasets & Governance"])


class ValidationRequest(BaseModel):
    """Validation rule batch request."""

    rules: list[dict[str, Any]]


@router.get("", response_model=list[DatasetOut])
def list_datasets(
    workspace_id: str | None = None,
    current_user: User = Depends(require_permission_dep(Permission.DATASETS_READ)),
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> list:
    """List datasets in current tenant."""
    return DatasetService(settings).list_datasets(
        session, current_user.tenant_id, workspace_id=workspace_id
    )


@router.post("/upload", response_model=DatasetOut, status_code=201)
async def upload_dataset(
    workspace_id: str = Form(...),
    name: str | None = Form(default=None),
    description: str = Form(default=""),
    file: UploadFile = File(...),
    current_user: User = Depends(require_permission_dep(Permission.DATASETS_WRITE)),
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> Any:
    """Upload CSV, Excel, JSON, or XML dataset."""
    content = await file.read()
    return DatasetService(settings).ingest_uploaded_bytes(
        session,
        tenant_id=current_user.tenant_id,
        workspace_id=workspace_id,
        owner_id=current_user.id,
        filename=file.filename or "dataset.csv",
        content=content,
        name=name,
        description=description,
    )


@router.get("/{dataset_id}/preview", response_model=DatasetPreviewResponse)
def preview_dataset(
    dataset_id: str,
    limit: int = 50,
    current_user: User = Depends(require_permission_dep(Permission.DATASETS_READ)),
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """Preview rows of a dataset."""
    return DatasetService(settings).preview(
        session, current_user.tenant_id, dataset_id, limit=limit
    )


@router.post("/{dataset_id}/clean")
def clean_dataset(
    dataset_id: str,
    current_user: User = Depends(require_permission_dep(Permission.DATASETS_WRITE)),
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """Clean missing values, duplicates, and outliers and save a new dataset version."""
    svc = DatasetService(settings)
    df = svc.load_dataframe(session, current_user.tenant_id, dataset_id)
    cleaned_df, report = DataCleaner.clean_standard(df)
    ver = svc.save_new_version(
        session,
        tenant_id=current_user.tenant_id,
        dataset_id=dataset_id,
        df=cleaned_df,
        change_summary="Automated standard data cleaning",
        actor_id=current_user.id,
    )
    return {
        "version_number": ver.version_number,
        "initial_rows": report.initial_rows,
        "final_rows": report.final_rows,
        "duplicates_removed": report.duplicates_removed,
        "missing_values_filled": report.missing_values_filled,
        "outliers_capped": report.outliers_capped,
    }


@router.get("/{dataset_id}/quality")
def assess_quality(
    dataset_id: str,
    current_user: User = Depends(require_permission_dep(Permission.GOVERNANCE_READ)),
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """Profile dataset quality and persist quality report."""
    svc = DatasetService(settings)
    df = svc.load_dataframe(session, current_user.tenant_id, dataset_id)
    report = DataQualityMonitor.assess_and_persist(
        session, tenant_id=current_user.tenant_id, dataset_id=dataset_id, df=df
    )
    pii = GovernanceService.scan_pii_columns(df)
    return {
        "overall_score": report.overall_score,
        "completeness_score": report.completeness_score,
        "uniqueness_score": report.uniqueness_score,
        "validity_score": report.validity_score,
        "missing_cells": report.missing_cells,
        "duplicate_rows": report.duplicate_rows,
        "issues": report.issues_json,
        "pii_findings": pii,
    }


@router.post("/{dataset_id}/validate")
def validate_dataset(
    dataset_id: str,
    payload: ValidationRequest,
    current_user: User = Depends(require_permission_dep(Permission.GOVERNANCE_READ)),
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """Run declarative validation rules against a dataset."""
    df = DatasetService(settings).load_dataframe(session, current_user.tenant_id, dataset_id)
    return DataValidationEngine.validate_all(df, payload.rules)


@router.get("/{dataset_id}/versions", response_model=list[DatasetVersionOut])
def list_versions(
    dataset_id: str,
    current_user: User = Depends(require_permission_dep(Permission.DATASETS_READ)),
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> list:
    """List immutable version history for a dataset."""
    return DatasetService(settings).list_versions(session, current_user.tenant_id, dataset_id)


@router.get("/{dataset_id}/export")
def export_dataset(
    dataset_id: str,
    target_format: DatasetFormat = DatasetFormat.CSV,
    current_user: User = Depends(require_permission_dep(Permission.DATASETS_EXPORT)),
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> FileResponse:
    """Export dataset in CSV, Excel, JSON, or XML format."""
    out_path = DatasetService(settings).export_dataset(
        session, current_user.tenant_id, dataset_id, target_format
    )
    return FileResponse(path=str(out_path), filename=out_path.name)
