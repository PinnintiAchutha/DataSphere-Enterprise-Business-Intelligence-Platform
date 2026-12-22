"""End-to-end regression scenarios verifying full BI platform workflows."""

from pathlib import Path

from datasphere.analytics import KpiAndPnlEngine
from datasphere.audit.service import AuditService
from datasphere.core.config import Settings
from datasphere.core.constants import AuditAction, ReportFormat
from datasphere.database.seed import seed_database
from datasphere.database.session import DatabaseManager
from datasphere.datasets.sample_generator import SampleDatasetGenerator
from datasphere.datasets.service import DatasetService
from datasphere.etl.pipeline import EtlPipelineService
from datasphere.etl.warehouse import WarehouseService
from datasphere.ml import ForecastingService
from datasphere.quality.governance import GovernanceService
from datasphere.quality.profiler import DataQualityMonitor
from datasphere.reporting import ReportingService


def test_full_platform_regression_pipeline(test_settings: Settings) -> None:
    """Verify full workflow: Ingest -> Profile -> Clean -> ETL -> Warehouse -> Forecast -> Report -> Audit."""
    db = DatabaseManager(test_settings)
    db.create_all()

    ds_svc = DatasetService(test_settings)
    etl_svc = EtlPipelineService(ds_svc)
    rep_svc = ReportingService(test_settings)
    audit_svc = AuditService()

    with db.session_scope() as session:
        seed = seed_database(session)
        tid = seed["tenant_id"]
        wid = seed["workspace_id"]

        raw_df = SampleDatasetGenerator.generate_sales_dataset(rows=50, seed=123)
        ds = ds_svc.register_dataframe(
            session,
            tenant_id=tid,
            workspace_id=wid,
            owner_id=None,
            name="Regression Batch",
            df=raw_df,
        )
        quality = DataQualityMonitor.assess_and_persist(
            session, tenant_id=tid, dataset_id=ds.id, df=raw_df
        )
        assert quality.overall_score == 100.0

        pipe = etl_svc.create_pipeline(
            session,
            tenant_id=tid,
            workspace_id=wid,
            name="Regression Warehouse Load",
            target_table="dw_fact_sales",
            source_dataset_id=ds.id,
        )
        run = etl_svc.run_pipeline(session, tid, pipe.id)
        assert run.rows_loaded == 50

        lineage = GovernanceService.get_lineage_for_entity(session, tid, "dw_fact_sales")
        assert len(lineage["upstream"]) >= 1

        wh_df = WarehouseService.load_sales_dataframe(session, tid)
        assert len(wh_df) == 410  # 360 seeded + 50 loaded

        fc = ForecastingService.forecast_revenue_from_sales(wh_df, horizon=3)
        assert len(fc["forecast"]) == 3

        kpis = KpiAndPnlEngine.list_evaluated_kpis(session, tid)
        assert len(kpis) == 2

        report = rep_svc.generate_executive_report(
            session,
            tenant_id=tid,
            workspace_id=wid,
            name="Regression Audit Report",
            export_format=ReportFormat.PDF,
        )
        assert Path(report.file_path).exists()

        audit_svc.record(
            session,
            tenant_id=tid,
            action=AuditAction.EXECUTE,
            resource_type="regression_pipeline",
            resource_id=pipe.id,
        )
        assert len(audit_svc.query_logs(session, tid, action="execute")) == 1
