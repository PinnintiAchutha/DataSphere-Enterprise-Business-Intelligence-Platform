"""Authentication service handling login, lockout, registration, tokens, and API keys."""

from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from datasphere.auth.schemas import (
    ApiKeyResponse,
    LoginRequest,
    RegisterRequest,
    TokenResponse,
)
from datasphere.core.config import Settings, get_settings
from datasphere.core.constants import AuditAction, UserRole
from datasphere.core.exceptions import (
    AuthenticationError,
    ConflictError,
    NotFoundError,
)
from datasphere.database.models import ApiKey, AuditLog, Tenant, User, UserSession
from datasphere.security.hashing import PasswordHasher
from datasphere.security.jwt import JWTManager


class AuthService:
    """Enterprise authentication service with account lockout and session tracking."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        self._hasher = PasswordHasher(min_length=self._settings.password_min_length)
        self._jwt = JWTManager(
            secret_key=self._settings.secret_key,
            algorithm=self._settings.jwt_algorithm,
            access_expire_minutes=self._settings.access_token_expire_minutes,
            refresh_expire_days=self._settings.refresh_token_expire_days,
        )

    def register(self, session: Session, payload: RegisterRequest) -> User:
        """Register a new user inside an active tenant."""
        self._hasher.validate_strength(payload.password)

        existing = session.scalar(select(User).where(User.email == payload.email.lower()))
        if existing is not None:
            raise ConflictError("A user with this email already exists.")

        tenant = session.scalar(
            select(Tenant).where(Tenant.slug == payload.tenant_slug, Tenant.is_active.is_(True))
        )
        if tenant is None:
            raise NotFoundError(f"Active tenant '{payload.tenant_slug}' not found.")

        user = User(
            tenant_id=tenant.id,
            email=payload.email.lower(),
            username=payload.username,
            full_name=payload.full_name,
            hashed_password=self._hasher.hash_password(payload.password),
            role=UserRole.VIEWER.value,
            department=payload.department,
        )
        session.add(user)
        session.flush()

        session.add(
            AuditLog(
                tenant_id=tenant.id,
                actor_id=user.id,
                actor_email=user.email,
                action=AuditAction.CREATE.value,
                resource_type="user",
                resource_id=user.id,
                details_json={"event": "user_registered"},
            )
        )
        return user

    def login(self, session: Session, payload: LoginRequest) -> TokenResponse:
        """Authenticate user credentials, enforce lockout, and issue JWT pair."""
        user = session.scalar(select(User).where(User.email == payload.email.lower()))
        if user is None:
            raise AuthenticationError("Invalid email or password.")

        if not user.is_active:
            raise AuthenticationError("User account is deactivated.")

        now = datetime.now(UTC)
        if user.locked_until is not None:
            locked_until = (
                user.locked_until.replace(tzinfo=UTC)
                if user.locked_until.tzinfo is None
                else user.locked_until
            )
            if locked_until > now:
                raise AuthenticationError(
                    "Account is temporarily locked due to repeated failed login attempts."
                )

        if not self._hasher.verify_password(payload.password, user.hashed_password):
            user.failed_login_attempts += 1
            if user.failed_login_attempts >= self._settings.max_login_attempts:
                user.locked_until = now + timedelta(minutes=self._settings.lockout_minutes)
            session.add(
                AuditLog(
                    tenant_id=user.tenant_id,
                    actor_id=user.id,
                    actor_email=user.email,
                    action=AuditAction.LOGIN_FAILED.value,
                    resource_type="user_session",
                    ip_address=payload.ip_address,
                )
            )
            session.flush()
            raise AuthenticationError("Invalid email or password.")

        user.failed_login_attempts = 0
        user.locked_until = None
        user.last_login_at = now

        access_token = self._jwt.create_access_token(user.id, user.tenant_id, user.role)
        refresh_token = self._jwt.create_refresh_token(user.id, user.tenant_id, user.role)
        refresh_claims = self._jwt.decode_token(refresh_token, expected_type="refresh")

        session.add(
            UserSession(
                tenant_id=user.tenant_id,
                user_id=user.id,
                token_jti=refresh_claims.jti,
                ip_address=payload.ip_address,
                user_agent=payload.user_agent[:255],
                expires_at=refresh_claims.exp,
            )
        )
        session.add(
            AuditLog(
                tenant_id=user.tenant_id,
                actor_id=user.id,
                actor_email=user.email,
                action=AuditAction.LOGIN.value,
                resource_type="user_session",
                ip_address=payload.ip_address,
            )
        )
        session.flush()

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in_seconds=self._settings.access_token_expire_minutes * 60,
            user_id=user.id,
            tenant_id=user.tenant_id,
            role=user.role,
        )

    def refresh_access_token(self, session: Session, refresh_token: str) -> TokenResponse:
        """Exchange a valid non-revoked refresh token for a new access token."""
        claims = self._jwt.decode_token(refresh_token, expected_type="refresh")
        stored_session = session.scalar(
            select(UserSession).where(UserSession.token_jti == claims.jti)
        )
        if stored_session is None or stored_session.is_revoked:
            raise AuthenticationError("Refresh session is invalid or revoked.")

        user = session.get(User, claims.sub)
        if user is None or not user.is_active:
            raise AuthenticationError("User account is inactive or missing.")

        new_access = self._jwt.create_access_token(user.id, user.tenant_id, user.role)
        return TokenResponse(
            access_token=new_access,
            refresh_token=refresh_token,
            expires_in_seconds=self._settings.access_token_expire_minutes * 60,
            user_id=user.id,
            tenant_id=user.tenant_id,
            role=user.role,
        )

    def logout(self, session: Session, refresh_token: str) -> None:
        """Revoke refresh token session."""
        claims = self._jwt.decode_token(refresh_token, expected_type="refresh")
        stored_session = session.scalar(
            select(UserSession).where(UserSession.token_jti == claims.jti)
        )
        if stored_session is not None:
            stored_session.is_revoked = True
            session.flush()
        self._jwt.revoke_token(refresh_token)

    def create_api_key(
        self, session: Session, user: User, name: str
    ) -> ApiKeyResponse:
        """Create a local hashed API key for programmatic BI access."""
        raw_key, key_hash = PasswordHasher.generate_api_key()
        record = ApiKey(
            tenant_id=user.tenant_id,
            user_id=user.id,
            name=name,
            key_prefix=raw_key[:14],
            key_hash=key_hash,
        )
        session.add(record)
        session.flush()
        return ApiKeyResponse(
            id=record.id,
            name=record.name,
            key_prefix=record.key_prefix,
            is_active=record.is_active,
            created_at=record.created_at,
            raw_key=raw_key,
        )
