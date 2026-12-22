"""ETL pipeline management and execution engine."""

from datetime import UTC, datetime
import time
from typing import Any

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from datasphere.core.constants import PipelineStatus
from datasphere.core.exceptions import NotFoundError
from datasphere.core.logging import get_logger
from datasphere.database.models import EtlPipeline, EtlRun, WarehouseFactSales
from datasphere.datasets.service import DatasetService
from datasphere.processing.cleaning import DataCleaner
from datasphere.processing.transforms import DataTransformer
from datasphere.quality.governance import GovernanceService

logger = get_logger("etl.pipeline")


class EtlPipelineService:
    """Creates, manages, and executes local ETL pipelines."""

    def __init__(self, dataset_service: DatasetService | None = None) -> None:
        self._datasets = dataset_service or DatasetService()

    def create_pipeline(
        self,
        session: Session,
        *,
        tenant_id: str,
        workspace_id: str,
        name: str,
        target_table: str,
        source_dataset_id: str | None = None,
        steps: list[dict[str, Any]] | None = None,
        description: str = "",
        schedule_cron: str = "",
    ) -> EtlPipeline:
        """Register a new ETL pipeline definition."""
        pipeline = EtlPipeline(
            tenant_id=tenant_id,
            workspace_id=workspace_id,
            name=name,
            description=description,
            source_dataset_id=source_dataset_id,
            target_table=target_table,
            steps_json=steps or [],
            schedule_cron=schedule_cron,
        )
        session.add(pipeline)
        session.flush()
        return pipeline

    def list_pipelines(self, session: Session, tenant_id: str) -> list[EtlPipeline]:
        """List all ETL pipelines for a tenant."""
        return list(
            session.scalars(
                select(EtlPipeline)
                .where(EtlPipeline.tenant_id == tenant_id)
                .order_by(EtlPipeline.created_at.desc())
            ).all()
        )

    def get_pipeline(
        self, session: Session, tenant_id: str, pipeline_id: str
    ) -> EtlPipeline:
        """Fetch a tenant-scoped ETL pipeline."""
        pipeline = session.scalar(
            select(EtlPipeline).where(
                EtlPipeline.id == pipeline_id,
                EtlPipeline.tenant_id == tenant_id,
            )
        )
        if pipeline is None:
            raise NotFoundError(f"ETL pipeline '{pipeline_id}' not found.")
        return pipeline

    def run_pipeline(
        self,
        session: Session,
        tenant_id: str,
        pipeline_id: str,
        *,
        override_df: pd.DataFrame | None = None,
    ) -> EtlRun:
        """Execute an ETL pipeline: Extract -> Clean/Transform -> Load -> Record Lineage."""
        pipeline = self.get_pipeline(session, tenant_id, pipeline_id)
        started = datetime.now(UTC)
        t0 = time.perf_counter()

        run = EtlRun(
            tenant_id=tenant_id,
            pipeline_id=pipeline.id,
            status=PipelineStatus.RUNNING.value,
            started_at=started,
        )
        session.add(run)
        session.flush()

        try:
            if override_df is not None:
                df = override_df.copy()
            elif pipeline.source_dataset_id:
                df = self._datasets.load_dataframe(
                    session, tenant_id, pipeline.source_dataset_id
                )
            else:
                df = pd.DataFrame()

            rows_extracted = len(df)
            cleaned_df, _ = DataCleaner.clean_standard(df) if not df.empty else (df, None)
            transformed_df = (
                DataTransformer.apply_steps(cleaned_df, pipeline.steps_json)
                if pipeline.steps_json and not cleaned_df.empty
                else cleaned_df
            )
            rows_transformed = len(transformed_df)

            rows_loaded = self._load_into_warehouse(
                session, tenant_id, pipeline.target_table, transformed_df
            )

            if pipeline.source_dataset_id:
                GovernanceService.record_lineage(
                    session,
                    tenant_id=tenant_id,
                    source_type="dataset",
                    source_id=pipeline.source_dataset_id,
                    target_type="warehouse_table",
                    target_id=pipeline.target_table,
                    transformation_name=pipeline.name,
                    metadata={"rows_loaded": rows_loaded},
                )

            run.status = PipelineStatus.SUCCEEDED.value
            run.rows_extracted = rows_extracted
            run.rows_transformed = rows_transformed
            run.rows_loaded = rows_loaded
            pipeline.last_status = PipelineStatus.SUCCEEDED.value
        except Exception as exc:
            logger.exception("ETL pipeline %s failed: %s", pipeline.id, exc)
            run.status = PipelineStatus.FAILED.value
            run.error_message = str(exc)
            pipeline.last_status = PipelineStatus.FAILED.value

        run.completed_at = datetime.now(UTC)
        run.duration_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        session.flush()
        return run

    @staticmethod
    def _load_into_warehouse(
        session: Session, tenant_id: str, target_table: str, df: pd.DataFrame
    ) -> int:
        if df.empty:
            return 0
        if target_table == "dw_fact_sales":
            loaded = 0
            for row in df.to_dict(orient="records"):
                order_date_raw = row.get("order_date")
                order_dt = (
                    pd.to_datetime(order_date_raw).to_pydatetime()
                    if order_date_raw is not None
                    else datetime.now(UTC)
                )
                fact = WarehouseFactSales(
                    tenant_id=tenant_id,
                    order_id=str(row.get("order_id", f"ETL-{loaded}")),
                    order_date=order_dt,
                    customer_id=str(row.get("customer_id", "CUST-000")),
                    customer_segment=str(row.get("customer_segment", "Enterprise")),
                    product_id=str(row.get("product_id", "PROD-000")),
                    product_name=str(row.get("product_name", "Unknown")),
                    category=str(row.get("category", "General")),
                    region=str(row.get("region", "Global")),
                    channel=str(row.get("channel", "Direct")),
                    quantity=int(row.get("quantity", 1)),
                    unit_price=float(row.get("unit_price", 0.0)),
                    discount_amount=float(row.get("discount", 0.0)),
                    revenue=float(row.get("revenue", 0.0)),
                    cost=float(row.get("cost", 0.0)),
                    profit=float(row.get("profit", 0.0)),
                )
                session.add(fact)
                loaded += 1
            session.flush()
            return loaded
        return len(df)

    def list_runs(
        self, session: Session, tenant_id: str, pipeline_id: str
    ) -> list[EtlRun]:
        """Return execution history for a pipeline."""
        self.get_pipeline(session, tenant_id, pipeline_id)
        return list(
            session.scalars(
                select(EtlRun)
                .where(EtlRun.pipeline_id == pipeline_id)
                .order_by(EtlRun.created_at.desc())
            ).all()
        )
