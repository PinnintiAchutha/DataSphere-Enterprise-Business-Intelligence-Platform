"""Symmetric field encryption for sensitive configuration and connection strings."""

import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken

from datasphere.core.exceptions import ValidationError


class FieldEncryptor:
    """Encrypts and decrypts sensitive strings using Fernet derived from app secret."""

    def __init__(self, secret_key: str) -> None:
        digest = hashlib.sha256(secret_key.encode("utf-8")).digest()
        fernet_key = base64.urlsafe_b64encode(digest)
        self._fernet = Fernet(fernet_key)

    def encrypt(self, plaintext: str) -> str:
        """Encrypt plaintext string into URL-safe token."""
        return self._fernet.encrypt(plaintext.encode("utf-8")).decode("utf-8")

    def decrypt(self, ciphertext: str) -> str:
        """Decrypt token back into plaintext string."""
        try:
            return self._fernet.decrypt(ciphertext.encode("utf-8")).decode("utf-8")
        except InvalidToken as exc:
            raise ValidationError("Unable to decrypt protected field.") from exc
