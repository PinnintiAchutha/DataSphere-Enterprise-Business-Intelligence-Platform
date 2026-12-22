"""Tests for EtlPipelineService and WarehouseService."""

from datasphere.core.config import Settings
from datasphere.core.constants import PipelineStatus
from datasphere.database.seed import seed_database
from datasphere.database.session import DatabaseManager
from datasphere.datasets.sample_generator import SampleDatasetGenerator
from datasphere.datasets.service import DatasetService
from datasphere.etl.pipeline import EtlPipelineService
from datasphere.etl.warehouse import WarehouseService


def test_etl_pipeline_execution_and_warehouse_rollup(test_settings: Settings) -> None:
    """EtlPipelineService should extract, clean, transform, load, and update warehouse metrics."""
    db = DatabaseManager(test_settings)
    db.create_all()
    ds_svc = DatasetService(test_settings)
    etl_svc = EtlPipelineService(ds_svc)

    with db.session_scope() as session:
        seed = seed_database(session)
        tid = seed["tenant_id"]

        before_summary = WarehouseService.get_executive_summary(session, tid)
        assert before_summary["total_orders"] == 360

        df = SampleDatasetGenerator.generate_sales_dataset(rows=20, seed=99)
        ds = ds_svc.register_dataframe(
            session,
            tenant_id=tid,
            workspace_id=seed["workspace_id"],
            owner_id=None,
            name="Extra Sales Batch",
            df=df,
        )

        pipeline = etl_svc.create_pipeline(
            session,
            tenant_id=tid,
            workspace_id=seed["workspace_id"],
            name="Load Extra Sales",
            target_table="dw_fact_sales",
            source_dataset_id=ds.id,
        )
        run = etl_svc.run_pipeline(session, tid, pipeline.id)
        assert run.status == PipelineStatus.SUCCEEDED.value
        assert run.rows_loaded == 20

        after_summary = WarehouseService.get_executive_summary(session, tid)
        assert after_summary["total_orders"] == 380

        rollup = WarehouseService.olap_rollup(session, tid, dimensions=["region"])
        assert len(rollup) >= 4
