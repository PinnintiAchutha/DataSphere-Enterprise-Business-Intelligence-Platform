"""Password hashing, verification, and API key generation using bcrypt and secrets."""

import hashlib
import hmac
import secrets
import string

import bcrypt

from datasphere.core.exceptions import ValidationError


class PasswordHasher:
    """Secure password hashing and policy validation using bcrypt."""

    def __init__(self, rounds: int = 12, min_length: int = 8) -> None:
        self._rounds = rounds
        self._min_length = min_length

    def validate_strength(self, password: str) -> None:
        """Enforce enterprise password complexity requirements."""
        if len(password) < self._min_length:
            raise ValidationError(
                f"Password must be at least {self._min_length} characters long."
            )
        has_upper = any(c.isupper() for c in password)
        has_lower = any(c.islower() for c in password)
        has_digit = any(c.isdigit() for c in password)
        if not (has_upper and has_lower and has_digit):
            raise ValidationError(
                "Password must contain uppercase, lowercase, and numeric characters."
            )

    def hash_password(self, password: str) -> str:
        """Hash a plaintext password with bcrypt."""
        salt = bcrypt.gensalt(rounds=self._rounds)
        hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
        return hashed.decode("utf-8")

    def verify_password(self, password: str, hashed_password: str) -> bool:
        """Verify a plaintext password against a bcrypt hash."""
        if not password or not hashed_password:
            return False
        try:
            return bcrypt.checkpw(
                password.encode("utf-8"), hashed_password.encode("utf-8")
            )
        except ValueError:
            return False

    @staticmethod
    def generate_api_key(prefix: str = "ds_live") -> tuple[str, str]:
        """Generate a random API key and its SHA-256 hash for storage."""
        alphabet = string.ascii_letters + string.digits
        raw_secret = "".join(secrets.choice(alphabet) for _ in range(36))
        full_key = f"{prefix}_{raw_secret}"
        key_hash = hashlib.sha256(full_key.encode("utf-8")).hexdigest()
        return full_key, key_hash

    @staticmethod
    def verify_api_key(raw_key: str, stored_hash: str) -> bool:
        """Constant-time verification of a raw API key against its SHA-256 hash."""
        candidate = hashlib.sha256(raw_key.encode("utf-8")).hexdigest()
        return hmac.compare_digest(candidate, stored_hash)
