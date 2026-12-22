"""Unit tests for core configuration, constants, exceptions, and logging."""

import json
import logging

import pytest

from datasphere.core.config import Settings
from datasphere.core.constants import Permission, UserRole
from datasphere.core.exceptions import (
    AuthenticationError,
    AuthorizationError,
    ConflictError,
    DataProcessingError,
    DataSphereError,
    NotFoundError,
    RateLimitError,
    ValidationError,
)
from datasphere.core.logging import JsonFormatter, configure_logging, get_logger


def test_settings_defaults_and_directories(test_settings: Settings) -> None:
    """Settings should create local storage directories and expose SQLite flag."""
    assert test_settings.app_name == "DataSphere"
    assert test_settings.is_sqlite is True
    assert test_settings.upload_dir.exists()
    assert test_settings.export_dir.exists()
    assert test_settings.warehouse_dir.exists()
    assert test_settings.max_upload_size_bytes == 100 * 1024 * 1024


def test_settings_rejects_short_secret_key() -> None:
    """Secret keys shorter than 16 chars should raise a validation error."""
    with pytest.raises(ValueError, match="at least 16 characters"):
        Settings(secret_key="too-short")


def test_exception_serialization() -> None:
    """Domain exceptions should serialize cleanly to API error dictionaries."""
    err = NotFoundError("Dataset 42 not found", details={"dataset_id": 42})
    assert err.status_code == 404
    assert err.error_code == "NOT_FOUND"
    payload = err.to_dict()
    assert payload["error"]["code"] == "NOT_FOUND"
    assert payload["error"]["details"]["dataset_id"] == 42


@pytest.mark.parametrize(
    ("exc_cls", "expected_status"),
    [
        (DataSphereError, 500),
        (AuthenticationError, 401),
        (AuthorizationError, 403),
        (NotFoundError, 404),
        (ConflictError, 409),
        (ValidationError, 422),
        (DataProcessingError, 400),
        (RateLimitError, 429),
    ],
)
def test_exception_status_codes(exc_cls: type[DataSphereError], expected_status: int) -> None:
    """Each exception class must map to the expected HTTP status code."""
    exc = exc_cls("test message")
    assert exc.status_code == expected_status


def test_json_logging_formatter() -> None:
    """JsonFormatter should emit valid JSON with optional context fields."""
    configure_logging(level="DEBUG", use_json=True)
    logger = get_logger("test")
    formatter = JsonFormatter()
    record = logger.makeRecord(
        name="datasphere.test",
        level=logging.INFO,
        fn="test.py",
        lno=10,
        msg="Processing dataset",
        args=(),
        exc_info=None,
        extra={"user_id": "u-1", "tenant_id": "t-1"},
    )
    parsed = json.loads(formatter.format(record))
    assert parsed["level"] == "INFO"
    assert parsed["message"] == "Processing dataset"
    assert parsed["user_id"] == "u-1"
    assert parsed["tenant_id"] == "t-1"


def test_roles_and_permissions_enums() -> None:
    """Core RBAC enums should contain expected enterprise roles and permissions."""
    assert UserRole.SUPER_ADMIN == "super_admin"
    assert Permission.ANALYTICS_RUN == "analytics:run"
