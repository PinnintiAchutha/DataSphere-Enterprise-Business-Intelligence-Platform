"""Pydantic schemas for Dataset Management."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class DatasetOut(BaseModel):
    """Dataset metadata response."""

    id: str
    tenant_id: str
    workspace_id: str
    name: str
    description: str
    source_format: str
    row_count: int
    column_count: int
    file_size_bytes: int
    current_version: int
    status: str
    quality_score: float
    classification: str
    created_at: datetime

    model_config = {"from_attributes": True}


class DatasetPreviewResponse(BaseModel):
    """Tabular preview of a dataset with selected columns."""

    dataset_id: str
    columns: list[str]
    total_rows: int
    rows: list[dict[str, Any]]


class DatasetVersionOut(BaseModel):
    """Dataset version history item."""

    id: str
    version_number: int
    row_count: int
    column_count: int
    checksum_sha256: str
    change_summary: str
    created_at: datetime

    model_config = {"from_attributes": True}
