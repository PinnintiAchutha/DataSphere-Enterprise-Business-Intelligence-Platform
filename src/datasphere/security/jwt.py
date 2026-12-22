"""Local JWT creation, validation, and refresh token management."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

import jwt

from datasphere.core.exceptions import AuthenticationError


@dataclass(frozen=True)
class TokenPayload:
    """Decoded JWT claims."""

    sub: str
    tenant_id: str
    role: str
    token_type: str
    jti: str
    exp: datetime
    iat: datetime


class JWTManager:
    """Stateless HMAC-SHA256 JWT manager requiring no external identity provider."""

    def __init__(
        self,
        secret_key: str,
        algorithm: str = "HS256",
        access_expire_minutes: int = 60,
        refresh_expire_days: int = 7,
    ) -> None:
        self._secret_key = secret_key
        self._algorithm = algorithm
        self._access_expire_minutes = access_expire_minutes
        self._refresh_expire_days = refresh_expire_days
        self._revoked_jtis: set[str] = set()

    def create_access_token(
        self,
        user_id: str,
        tenant_id: str,
        role: str,
        extra_claims: dict[str, Any] | None = None,
    ) -> str:
        """Issue a signed short-lived access token."""
        now = datetime.now(UTC)
        exp = now + timedelta(minutes=self._access_expire_minutes)
        payload: dict[str, Any] = {
            "sub": user_id,
            "tenant_id": tenant_id,
            "role": role,
            "token_type": "access",
            "jti": str(uuid4()),
            "iat": now,
            "exp": exp,
        }
        if extra_claims:
            payload.update(extra_claims)
        return jwt.encode(payload, self._secret_key, algorithm=self._algorithm)

    def create_refresh_token(self, user_id: str, tenant_id: str, role: str) -> str:
        """Issue a signed longer-lived refresh token."""
        now = datetime.now(UTC)
        exp = now + timedelta(days=self._refresh_expire_days)
        payload = {
            "sub": user_id,
            "tenant_id": tenant_id,
            "role": role,
            "token_type": "refresh",
            "jti": str(uuid4()),
            "iat": now,
            "exp": exp,
        }
        return jwt.encode(payload, self._secret_key, algorithm=self._algorithm)

    def decode_token(
        self, token: str, expected_type: str | None = "access"
    ) -> TokenPayload:
        """Validate signature, expiration, revocation, and token type."""
        try:
            raw = jwt.decode(
                token,
                self._secret_key,
                algorithms=[self._algorithm],
            )
        except jwt.ExpiredSignatureError as exc:
            raise AuthenticationError("Token has expired.") from exc
        except jwt.InvalidTokenError as exc:
            raise AuthenticationError("Invalid authentication token.") from exc

        jti = str(raw.get("jti", ""))
        if jti in self._revoked_jtis:
            raise AuthenticationError("Token has been revoked.")

        token_type = str(raw.get("token_type", ""))
        if expected_type and token_type != expected_type:
            raise AuthenticationError(
                f"Invalid token type: expected '{expected_type}'."
            )

        return TokenPayload(
            sub=str(raw["sub"]),
            tenant_id=str(raw["tenant_id"]),
            role=str(raw["role"]),
            token_type=token_type,
            jti=jti,
            exp=datetime.fromtimestamp(raw["exp"], tz=UTC),
            iat=datetime.fromtimestamp(raw["iat"], tz=UTC),
        )

    def revoke_token(self, token: str) -> None:
        """Revoke a token by recording its JTI."""
        payload = self.decode_token(token, expected_type=None)
        self._revoked_jtis.add(payload.jti)
