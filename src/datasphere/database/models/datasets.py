"""ORM models for datasets, versions, columns, data quality, validation, and lineage."""

from sqlalchemy import JSON, Boolean, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from datasphere.core.constants import DatasetStatus
from datasphere.database.base import Base, TenantScopedMixin, TimestampMixin, UUIDPrimaryKeyMixin


class Dataset(Base, UUIDPrimaryKeyMixin, TimestampMixin, TenantScopedMixin):
    """Managed dataset metadata and storage pointer."""

    __tablename__ = "datasets"

    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    owner_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    source_format: Mapped[str] = mapped_column(String(20), nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    row_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    column_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    current_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    status: Mapped[str] = mapped_column(
        String(30), default=DatasetStatus.PENDING.value, nullable=False
    )
    quality_score: Mapped[float] = mapped_column(Float, default=100.0, nullable=False)
    classification: Mapped[str] = mapped_column(String(50), default="internal", nullable=False)
    tags_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    versions: Mapped[list["DatasetVersion"]] = relationship(
        back_populates="dataset", cascade="all, delete-orphan"
    )
    columns: Mapped[list["DatasetColumn"]] = relationship(
        back_populates="dataset", cascade="all, delete-orphan"
    )
    quality_reports: Mapped[list["DataQualityReport"]] = relationship(
        back_populates="dataset", cascade="all, delete-orphan"
    )


class DatasetVersion(Base, UUIDPrimaryKeyMixin, TimestampMixin, TenantScopedMixin):
    """Immutable snapshot version of a dataset."""

    __tablename__ = "dataset_versions"

    dataset_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    row_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    column_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    checksum_sha256: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    change_summary: Mapped[str] = mapped_column(Text, default="Initial upload", nullable=False)
    created_by: Mapped[str | None] = mapped_column(String(36), nullable=True)

    dataset: Mapped["Dataset"] = relationship(back_populates="versions")


class DatasetColumn(Base, UUIDPrimaryKeyMixin, TimestampMixin, TenantScopedMixin):
    """Column-level schema and profiling statistics for a dataset."""

    __tablename__ = "dataset_columns"

    dataset_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    data_type: Mapped[str] = mapped_column(String(50), nullable=False)
    nullable: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    null_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    unique_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_pii: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    stats_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    dataset: Mapped["Dataset"] = relationship(back_populates="columns")


class DataQualityReport(Base, UUIDPrimaryKeyMixin, TimestampMixin, TenantScopedMixin):
    """Stored data quality assessment for a dataset."""

    __tablename__ = "data_quality_reports"

    dataset_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    overall_score: Mapped[float] = mapped_column(Float, nullable=False)
    completeness_score: Mapped[float] = mapped_column(Float, nullable=False)
    uniqueness_score: Mapped[float] = mapped_column(Float, nullable=False)
    validity_score: Mapped[float] = mapped_column(Float, nullable=False)
    missing_cells: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    duplicate_rows: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    issues_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    dataset: Mapped["Dataset"] = relationship(back_populates="quality_reports")


class ValidationRule(Base, UUIDPrimaryKeyMixin, TimestampMixin, TenantScopedMixin):
    """Reusable data validation rule for governance and ingestion gates."""

    __tablename__ = "validation_rules"

    dataset_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    column_name: Mapped[str] = mapped_column(String(150), nullable=False)
    rule_type: Mapped[str] = mapped_column(String(50), nullable=False)
    parameters_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    severity: Mapped[str] = mapped_column(String(20), default="error", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class DataLineage(Base, UUIDPrimaryKeyMixin, TimestampMixin, TenantScopedMixin):
    """Tracks upstream-to-downstream dataset and warehouse lineage."""

    __tablename__ = "data_lineage"

    source_type: Mapped[str] = mapped_column(String(50), nullable=False)
    source_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    target_type: Mapped[str] = mapped_column(String(50), nullable=False)
    target_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    transformation_name: Mapped[str] = mapped_column(String(150), nullable=False)
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
