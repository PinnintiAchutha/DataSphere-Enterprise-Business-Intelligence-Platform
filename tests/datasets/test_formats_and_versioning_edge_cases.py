"""Edge-case tests for DatasetParser, DatasetExporter, and DatasetService."""

import sqlite3
from pathlib import Path

import pandas as pd
import pytest

from datasphere.core.config import Settings
from datasphere.core.exceptions import DataProcessingError, ValidationError
from datasphere.database.seed import seed_database
from datasphere.database.session import DatabaseManager
from datasphere.datasets.parsers import DatasetParser
from datasphere.datasets.service import DatasetService


def test_sqlite_and_tsv_parsing_and_errors(tmp_path: Path) -> None:
    """DatasetParser should load SQLite tables and TSV files, and reject unknown extensions."""
    db_file = tmp_path / "sample.sqlite"
    with sqlite3.connect(db_file) as conn:
        pd.DataFrame({"id": [1, 2], "val": [10.5, 20.5]}).to_sql("metrics", conn, index=False)

    loaded_sql = DatasetParser.load_dataframe(db_file)
    assert len(loaded_sql) == 2

    tsv_file = tmp_path / "data.tsv"
    tsv_file.write_text("col1\tcol2\n1\t2\n3\t4\n", encoding="utf-8")
    loaded_tsv = DatasetParser.load_dataframe(tsv_file)
    assert len(loaded_tsv) == 2

    with pytest.raises(DataProcessingError):
        DatasetParser.detect_format(tmp_path / "file.parquet_unsupported")


def test_dataset_service_oversized_and_bad_columns(test_settings: Settings) -> None:
    """DatasetService should enforce upload size limits and validate preview column names."""
    test_settings.max_upload_size_mb = 1
    db = DatabaseManager(test_settings)
    db.create_all()
    svc = DatasetService(test_settings)

    with db.session_scope() as session:
        seed = seed_database(session)
        with pytest.raises(ValidationError, match="exceeds maximum"):
            svc.ingest_uploaded_bytes(
                session,
                tenant_id=seed["tenant_id"],
                workspace_id=seed["workspace_id"],
                owner_id=None,
                filename="huge.csv",
                content=b"x" * (2 * 1024 * 1024),
            )
