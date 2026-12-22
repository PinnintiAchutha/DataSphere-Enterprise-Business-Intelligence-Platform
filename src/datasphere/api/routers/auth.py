"""Authentication API router."""

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from datasphere.auth.dependencies import get_current_user
from datasphere.auth.schemas import (
    ApiKeyCreateRequest,
    ApiKeyResponse,
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
)
from datasphere.auth.service import AuthService
from datasphere.core.config import Settings, get_settings
from datasphere.database.models import User
from datasphere.database.session import get_db_session
from datasphere.users.schemas import UserOut

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserOut, status_code=201)
def register_user(
    payload: RegisterRequest,
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> User:
    """Register a new user in an active tenant."""
    return AuthService(settings).register(session, payload)


@router.post("/login", response_model=TokenResponse)
def login_user(
    payload: LoginRequest,
    request: Request,
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> TokenResponse:
    """Authenticate user and issue JWT access + refresh tokens."""
    if request.client and payload.ip_address == "127.0.0.1":
        payload.ip_address = request.client.host
    return AuthService(settings).login(session, payload)


@router.post("/refresh", response_model=TokenResponse)
def refresh_token(
    payload: RefreshRequest,
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> TokenResponse:
    """Exchange a valid refresh token for a new access token."""
    return AuthService(settings).refresh_access_token(session, payload.refresh_token)


@router.post("/logout", status_code=204)
def logout_user(
    payload: RefreshRequest,
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> None:
    """Revoke refresh token session."""
    AuthService(settings).logout(session, payload.refresh_token)


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)) -> User:
    """Return the currently authenticated user profile."""
    return current_user


@router.post("/api-keys", response_model=ApiKeyResponse, status_code=201)
def create_api_key(
    payload: ApiKeyCreateRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> ApiKeyResponse:
    """Create a local service API key for the current user."""
    return AuthService(settings).create_api_key(session, current_user, payload.name)
