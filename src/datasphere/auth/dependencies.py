"""FastAPI authentication and RBAC dependencies."""

import hashlib
from collections.abc import Callable

from fastapi import Depends, Header
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from datasphere.core.config import Settings, get_settings
from datasphere.core.constants import Permission
from datasphere.core.exceptions import AuthenticationError
from datasphere.database.models import ApiKey, User
from datasphere.database.session import get_db_session
from datasphere.security.jwt import JWTManager
from datasphere.security.rbac import require_permissions

_bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> User:
    """Resolve authenticated User from Bearer JWT or X-API-Key header."""
    if credentials is not None and credentials.credentials:
        jwt_mgr = JWTManager(
            secret_key=settings.secret_key,
            algorithm=settings.jwt_algorithm,
        )
        claims = jwt_mgr.decode_token(credentials.credentials, expected_type="access")
        user = session.get(User, claims.sub)
        if user is None or not user.is_active:
            raise AuthenticationError("User not found or inactive.")
        return user

    if x_api_key:
        key_hash = hashlib.sha256(x_api_key.encode("utf-8")).hexdigest()
        api_key = session.scalar(
            select(ApiKey).where(ApiKey.key_hash == key_hash, ApiKey.is_active.is_(True))
        )
        if api_key is None:
            raise AuthenticationError("Invalid API key.")
        user = session.get(User, api_key.user_id)
        if user is None or not user.is_active:
            raise AuthenticationError("API key owner is inactive.")
        return user

    raise AuthenticationError("Missing authentication credentials.")


def require_permission_dep(*permissions: Permission) -> Callable[[User], User]:
    """Return a FastAPI dependency enforcing all specified RBAC permissions."""

    def _dependency(current_user: User = Depends(get_current_user)) -> User:
        require_permissions(current_user.role, permissions)
        return current_user

    return _dependency
