"""Shared pytest fixtures for DataSphere."""

from collections.abc import Generator
from pathlib import Path

import pytest

from datasphere.core.config import Settings


@pytest.fixture()
def test_settings(tmp_path: Path) -> Generator[Settings, None, None]:
    """Provide isolated test Settings backed by a temporary directory."""
    settings = Settings(
        app_env="testing",
        debug=True,
        database_url=f"sqlite:///{tmp_path / 'test_datasphere.db'}",
        data_dir=tmp_path / "data",
        upload_dir=tmp_path / "data" / "uploads",
        export_dir=tmp_path / "data" / "exports",
        warehouse_dir=tmp_path / "data" / "warehouse",
        secret_key="test-secret-key-for-datasphere-unit-tests-2026",
    )
    settings.ensure_directories()
    yield settings
