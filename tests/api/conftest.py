"""Shared FastAPI TestClient fixtures with isolated SQLite DB and Settings."""

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

from datasphere.api.app import create_app
from datasphere.core.config import Settings, get_settings
from datasphere.database.session import DatabaseManager, get_db_session


@pytest.fixture()
def api_client(test_settings: Settings) -> Generator[TestClient, None, None]:
    """Yield an authenticated-ready FastAPI TestClient backed by a fresh temp DB."""
    db_mgr = DatabaseManager(test_settings)
    db_mgr.create_all()

    app = create_app(test_settings)

    def _override_settings() -> Settings:
        return test_settings

    def _override_db_session():
        session = db_mgr.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    app.dependency_overrides[get_settings] = _override_settings
    app.dependency_overrides[get_db_session] = _override_db_session

    with TestClient(app) as client:
        yield client
