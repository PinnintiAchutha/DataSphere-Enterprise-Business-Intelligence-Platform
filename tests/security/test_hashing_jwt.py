"""Tests for password hashing, API keys, and JWT lifecycle."""

import pytest

from datasphere.core.exceptions import AuthenticationError, ValidationError
from datasphere.security.hashing import PasswordHasher
from datasphere.security.jwt import JWTManager


def test_password_hashing_and_policy() -> None:
    """PasswordHasher should enforce complexity and verify bcrypt hashes."""
    hasher = PasswordHasher(rounds=4, min_length=8)
    with pytest.raises(ValidationError):
        hasher.validate_strength("short")
    with pytest.raises(ValidationError):
        hasher.validate_strength("alllowercase1")

    hasher.validate_strength("Enterprise123")
    hashed = hasher.hash_password("Enterprise123")
    assert hasher.verify_password("Enterprise123", hashed) is True
    assert hasher.verify_password("WrongPass123", hashed) is False


def test_api_key_generation_and_verification() -> None:
    """API keys should verify via constant-time SHA-256 comparison."""
    raw_key, key_hash = PasswordHasher.generate_api_key()
    assert raw_key.startswith("ds_live_")
    assert PasswordHasher.verify_api_key(raw_key, key_hash) is True
    assert PasswordHasher.verify_api_key("ds_live_wrong", key_hash) is False


def test_jwt_issue_decode_and_revoke() -> None:
    """JWTManager should issue, decode, validate type, and revoke tokens."""
    mgr = JWTManager(secret_key="test-jwt-secret-key-for-datasphere-2026")
    access = mgr.create_access_token("u-1", "t-1", "bi_analyst")
    refresh = mgr.create_refresh_token("u-1", "t-1", "bi_analyst")

    decoded = mgr.decode_token(access, expected_type="access")
    assert decoded.sub == "u-1"
    assert decoded.tenant_id == "t-1"
    assert decoded.role == "bi_analyst"

    with pytest.raises(AuthenticationError, match="Invalid token type"):
        mgr.decode_token(refresh, expected_type="access")

    mgr.revoke_token(access)
    with pytest.raises(AuthenticationError, match="revoked"):
        mgr.decode_token(access, expected_type="access")
