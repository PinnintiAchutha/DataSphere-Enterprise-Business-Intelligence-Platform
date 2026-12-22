"""Dataset management service: upload, schema inference, preview, versioning, export."""

import hashlib
from pathlib import Path
from typing import Any
from uuid import uuid4

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from datasphere.core.config import Settings, get_settings
from datasphere.core.constants import DatasetFormat, DatasetStatus
from datasphere.core.exceptions import NotFoundError, ValidationError
from datasphere.database.models import Dataset, DatasetColumn, DatasetVersion
from datasphere.datasets.parsers import DatasetExporter, DatasetParser
from datasphere.security.sanitizer import InputSanitizer


class DatasetService:
    """Manages local dataset storage, versioning, column metadata, and exports."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        self._settings.ensure_directories()

    def register_dataframe(
        self,
        session: Session,
        *,
        tenant_id: str,
        workspace_id: str,
        owner_id: str | None,
        name: str,
        df: pd.DataFrame,
        description: str = "",
        fmt: DatasetFormat = DatasetFormat.CSV,
        classification: str = "internal",
    ) -> Dataset:
        """Persist a DataFrame as a managed dataset with initial version and column schema."""
        safe_name = InputSanitizer.sanitize_filename(f"{name}.{fmt.value}")
        dest = self._settings.upload_dir / tenant_id / f"{uuid4().hex}_{safe_name}"
        DatasetExporter.export_dataframe(df, dest, fmt)

        file_bytes = dest.read_bytes()
        checksum = hashlib.sha256(file_bytes).hexdigest()

        dataset = Dataset(
            tenant_id=tenant_id,
            workspace_id=workspace_id,
            owner_id=owner_id,
            name=name,
            description=description,
            source_format=fmt.value,
            file_path=str(dest),
            row_count=int(len(df)),
            column_count=int(len(df.columns)),
            file_size_bytes=len(file_bytes),
            current_version=1,
            status=DatasetStatus.VALIDATED.value,
            classification=classification,
        )
        session.add(dataset)
        session.flush()

        session.add(
            DatasetVersion(
                tenant_id=tenant_id,
                dataset_id=dataset.id,
                version_number=1,
                file_path=str(dest),
                row_count=dataset.row_count,
                column_count=dataset.column_count,
                checksum_sha256=checksum,
                change_summary="Initial ingestion",
                created_by=owner_id,
            )
        )
        self._sync_columns(session, tenant_id, dataset.id, df)
        session.flush()
        return dataset

    def ingest_uploaded_bytes(
        self,
        session: Session,
        *,
        tenant_id: str,
        workspace_id: str,
        owner_id: str | None,
        filename: str,
        content: bytes,
        name: str | None = None,
        description: str = "",
    ) -> Dataset:
        """Save uploaded bytes, parse into DataFrame, and register dataset."""
        if len(content) > self._settings.max_upload_size_bytes:
            raise ValidationError("Uploaded file exceeds maximum allowed size.")
        safe_filename = InputSanitizer.sanitize_filename(filename)
        dest = self._settings.upload_dir / tenant_id / f"{uuid4().hex}_{safe_filename}"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(content)

        fmt = DatasetParser.detect_format(dest)
        df = DatasetParser.load_dataframe(dest, fmt=fmt)
        checksum = hashlib.sha256(content).hexdigest()

        dataset = Dataset(
            tenant_id=tenant_id,
            workspace_id=workspace_id,
            owner_id=owner_id,
            name=name or Path(safe_filename).stem,
            description=description,
            source_format=fmt.value,
            file_path=str(dest),
            row_count=int(len(df)),
            column_count=int(len(df.columns)),
            file_size_bytes=len(content),
            current_version=1,
            status=DatasetStatus.VALIDATED.value,
        )
        session.add(dataset)
        session.flush()

        session.add(
            DatasetVersion(
                tenant_id=tenant_id,
                dataset_id=dataset.id,
                version_number=1,
                file_path=str(dest),
                row_count=dataset.row_count,
                column_count=dataset.column_count,
                checksum_sha256=checksum,
                change_summary=f"Uploaded {safe_filename}",
                created_by=owner_id,
            )
        )
        self._sync_columns(session, tenant_id, dataset.id, df)
        session.flush()
        return dataset

    def _sync_columns(
        self, session: Session, tenant_id: str, dataset_id: str, df: pd.DataFrame
    ) -> None:
        for col in df.columns:
            series = df[col]
            col_name = str(col)
            is_pii = any(
                token in col_name.lower()
                for token in ("email", "phone", "ssn", "password", "address")
            )
            session.add(
                DatasetColumn(
                    tenant_id=tenant_id,
                    dataset_id=dataset_id,
                    name=col_name,
                    data_type=str(series.dtype),
                    nullable=bool(series.isna().any()),
                    null_count=int(series.isna().sum()),
                    unique_count=int(series.nunique(dropna=True)),
                    is_pii=is_pii,
                )
            )

    def list_datasets(
        self, session: Session, tenant_id: str, workspace_id: str | None = None
    ) -> list[Dataset]:
        """List datasets in a tenant (optionally filtered by workspace)."""
        stmt = select(Dataset).where(Dataset.tenant_id == tenant_id)
        if workspace_id:
            stmt = stmt.where(Dataset.workspace_id == workspace_id)
        stmt = stmt.order_by(Dataset.created_at.desc())
        return list(session.scalars(stmt).all())

    def get_dataset(self, session: Session, tenant_id: str, dataset_id: str) -> Dataset:
        """Fetch a tenant-scoped dataset."""
        ds = session.scalar(
            select(Dataset).where(Dataset.id == dataset_id, Dataset.tenant_id == tenant_id)
        )
        if ds is None:
            raise NotFoundError(f"Dataset '{dataset_id}' not found.")
        return ds

    def load_dataframe(self, session: Session, tenant_id: str, dataset_id: str) -> pd.DataFrame:
        """Load the current version of a dataset into a DataFrame."""
        ds = self.get_dataset(session, tenant_id, dataset_id)
        return DatasetParser.load_dataframe(Path(ds.file_path), fmt=DatasetFormat(ds.source_format))

    def preview(
        self,
        session: Session,
        tenant_id: str,
        dataset_id: str,
        *,
        columns: list[str] | None = None,
        limit: int = 50,
    ) -> dict[str, Any]:
        """Return a row-limited preview with optional column projection."""
        df = self.load_dataframe(session, tenant_id, dataset_id)
        if columns:
            missing = [c for c in columns if c not in df.columns]
            if missing:
                raise ValidationError(f"Unknown columns: {missing}")
            df = df[columns]
        sliced = df.head(limit).where(pd.notnull(df.head(limit)), None)
        return {
            "dataset_id": dataset_id,
            "columns": [str(c) for c in sliced.columns],
            "total_rows": int(len(df)),
            "rows": sliced.to_dict(orient="records"),
        }

    def save_new_version(
        self,
        session: Session,
        *,
        tenant_id: str,
        dataset_id: str,
        df: pd.DataFrame,
        change_summary: str,
        actor_id: str | None = None,
    ) -> DatasetVersion:
        """Create an immutable new version of an existing dataset."""
        ds = self.get_dataset(session, tenant_id, dataset_id)
        next_ver = ds.current_version + 1
        fmt = DatasetFormat(ds.source_format)
        dest = self._settings.upload_dir / tenant_id / f"{ds.id}_v{next_ver}.{fmt.value}"
        DatasetExporter.export_dataframe(df, dest, fmt)
        checksum = hashlib.sha256(dest.read_bytes()).hexdigest()

        ds.current_version = next_ver
        ds.file_path = str(dest)
        ds.row_count = int(len(df))
        ds.column_count = int(len(df.columns))

        ver = DatasetVersion(
            tenant_id=tenant_id,
            dataset_id=ds.id,
            version_number=next_ver,
            file_path=str(dest),
            row_count=ds.row_count,
            column_count=ds.column_count,
            checksum_sha256=checksum,
            change_summary=change_summary,
            created_by=actor_id,
        )
        session.add(ver)
        session.flush()
        return ver

    def list_versions(
        self, session: Session, tenant_id: str, dataset_id: str
    ) -> list[DatasetVersion]:
        """Return version history for a dataset."""
        self.get_dataset(session, tenant_id, dataset_id)
        return list(
            session.scalars(
                select(DatasetVersion)
                .where(DatasetVersion.dataset_id == dataset_id)
                .order_by(DatasetVersion.version_number.desc())
            ).all()
        )

    def export_dataset(
        self,
        session: Session,
        tenant_id: str,
        dataset_id: str,
        target_format: DatasetFormat,
    ) -> Path:
        """Export a dataset to a requested format in the local export directory."""
        ds = self.get_dataset(session, tenant_id, dataset_id)
        df = self.load_dataframe(session, tenant_id, dataset_id)
        out_path = self._settings.export_dir / tenant_id / f"{ds.id}_export.{target_format.value}"
        return DatasetExporter.export_dataframe(df, out_path, target_format)
