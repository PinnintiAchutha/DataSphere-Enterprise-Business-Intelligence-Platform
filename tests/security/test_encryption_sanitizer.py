"""Tests for field encryption and input sanitization."""

import pytest

from datasphere.core.exceptions import ValidationError
from datasphere.security.encryption import FieldEncryptor
from datasphere.security.sanitizer import InputSanitizer


def test_field_encryptor_roundtrip() -> None:
    """FieldEncryptor should encrypt and decrypt sensitive strings."""
    enc = FieldEncryptor("datasphere-test-encryption-secret-2026")
    secret = "postgresql://user:pass@localhost:5432/bi"
    token = enc.encrypt(secret)
    assert token != secret
    assert enc.decrypt(token) == secret

    with pytest.raises(ValidationError):
        enc.decrypt("not-valid-fernet-token")


def test_input_sanitizer() -> None:
    """InputSanitizer should block path traversal and dangerous SQL keywords."""
    assert InputSanitizer.sanitize_filename("../../evil/sales data.csv") == "sales_data.csv"
    assert InputSanitizer.validate_identifier("total_revenue_usd") == "total_revenue_usd"
    with pytest.raises(ValidationError):
        InputSanitizer.validate_identifier("1invalid-col;")
    with pytest.raises(ValidationError):
        InputSanitizer.assert_safe_read_only_sql("revenue > 100; DROP TABLE users")
    assert InputSanitizer.mask_sensitive_value("secret_token_9876", 4) == "*************9876"
