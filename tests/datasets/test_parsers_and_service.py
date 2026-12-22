"""Tests for DatasetParser, DatasetExporter, SampleDatasetGenerator, and DatasetService."""

from pathlib import Path

from datasphere.core.config import Settings
from datasphere.core.constants import DatasetFormat
from datasphere.database.seed import seed_database
from datasphere.database.session import DatabaseManager
from datasphere.datasets.parsers import DatasetExporter, DatasetParser
from datasphere.datasets.sample_generator import SampleDatasetGenerator
from datasphere.datasets.service import DatasetService


def test_parsers_and_exporters_roundtrip(tmp_path: Path) -> None:
    """DatasetParser & DatasetExporter should roundtrip CSV, Excel, JSON, and XML."""
    df = SampleDatasetGenerator.generate_sales_dataset(rows=25, seed=7)
    for fmt in (DatasetFormat.CSV, DatasetFormat.EXCEL, DatasetFormat.JSON, DatasetFormat.XML):
        out = DatasetExporter.export_dataframe(df, tmp_path / f"sales.{fmt.value}", fmt)
        loaded = DatasetParser.load_dataframe(out, fmt=fmt)
        assert len(loaded) == 25
        assert "revenue" in loaded.columns


def test_dataset_service_lifecycle(test_settings: Settings) -> None:
    """DatasetService should ingest, preview, version, and export datasets."""
    db = DatabaseManager(test_settings)
    db.create_all()
    svc = DatasetService(test_settings)

    with db.session_scope() as session:
        seed = seed_database(session)
        df = SampleDatasetGenerator.generate_customers_dataset(rows=40)
        csv_bytes = df.to_csv(index=False).encode("utf-8")

        ds = svc.ingest_uploaded_bytes(
            session,
            tenant_id=seed["tenant_id"],
            workspace_id=seed["workspace_id"],
            owner_id=None,
            filename="customers_q1.csv",
            content=csv_bytes,
        )
        assert ds.row_count == 40
        assert ds.current_version == 1

        preview = svc.preview(
            session, seed["tenant_id"], ds.id, columns=["customer_id", "monthly_spend"], limit=5
        )
        assert len(preview["rows"]) == 5
        assert preview["columns"] == ["customer_id", "monthly_spend"]

        ver = svc.save_new_version(
            session,
            tenant_id=seed["tenant_id"],
            dataset_id=ds.id,
            df=df.head(30),
            change_summary="Filtered top 30 customers",
        )
        assert ver.version_number == 2
        assert len(svc.list_versions(session, seed["tenant_id"], ds.id)) == 2

        exported = svc.export_dataset(session, seed["tenant_id"], ds.id, DatasetFormat.EXCEL)
        assert exported.exists()
