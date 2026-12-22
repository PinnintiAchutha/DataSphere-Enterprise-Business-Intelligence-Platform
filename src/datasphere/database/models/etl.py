"""ORM models for ETL pipelines, runs, and simulated enterprise data warehouse."""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from datasphere.core.constants import PipelineStatus
from datasphere.database.base import Base, TenantScopedMixin, TimestampMixin, UUIDPrimaryKeyMixin


class EtlPipeline(Base, UUIDPrimaryKeyMixin, TimestampMixin, TenantScopedMixin):
    """Configurable ETL pipeline definition."""

    __tablename__ = "etl_pipelines"

    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    source_dataset_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    target_table: Mapped[str] = mapped_column(String(150), nullable=False)
    steps_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    schedule_cron: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_status: Mapped[str] = mapped_column(
        String(30), default=PipelineStatus.IDLE.value, nullable=False
    )

    runs: Mapped[list["EtlRun"]] = relationship(
        back_populates="pipeline", cascade="all, delete-orphan"
    )


class EtlRun(Base, UUIDPrimaryKeyMixin, TimestampMixin, TenantScopedMixin):
    """Execution history record for an ETL pipeline."""

    __tablename__ = "etl_runs"

    pipeline_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("etl_pipelines.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(
        String(30), default=PipelineStatus.RUNNING.value, nullable=False
    )
    rows_extracted: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    rows_transformed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    rows_loaded: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    duration_ms: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    error_message: Mapped[str] = mapped_column(Text, default="", nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    pipeline: Mapped["EtlPipeline"] = relationship(back_populates="runs")


class WarehouseFactSales(Base, UUIDPrimaryKeyMixin, TimestampMixin, TenantScopedMixin):
    """Simulated star-schema fact table powering enterprise BI dashboards."""

    __tablename__ = "dw_fact_sales"

    order_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    order_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    customer_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    customer_segment: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    product_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    product_name: Mapped[str] = mapped_column(String(150), nullable=False)
    category: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    region: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    channel: Mapped[str] = mapped_column(String(50), default="Direct", nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_price: Mapped[float] = mapped_column(Float, nullable=False)
    discount_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    revenue: Mapped[float] = mapped_column(Float, nullable=False)
    cost: Mapped[float] = mapped_column(Float, nullable=False)
    profit: Mapped[float] = mapped_column(Float, nullable=False)
