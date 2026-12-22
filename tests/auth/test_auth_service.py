"""Tests for AuthService login, registration, lockout, refresh, logout, and API keys."""

import pytest

from datasphere.auth.schemas import LoginRequest, RegisterRequest
from datasphere.auth.service import AuthService
from datasphere.core.config import Settings
from datasphere.core.exceptions import AuthenticationError, ConflictError
from datasphere.database.seed import seed_database
from datasphere.database.session import DatabaseManager


def test_register_and_login_flow(test_settings: Settings) -> None:
    """Users should register, log in, refresh tokens, and log out."""
    db = DatabaseManager(test_settings)
    db.create_all()
    auth = AuthService(test_settings)

    with db.session_scope() as session:
        seed_database(session)
        user = auth.register(
            session,
            RegisterRequest(
                email="newuser@datasphere.io",
                username="newuser",
                full_name="New Analyst",
                password="Password123",
            ),
        )
        assert user.email == "newuser@datasphere.io"

        with pytest.raises(ConflictError):
            auth.register(
                session,
                RegisterRequest(
                    email="newuser@datasphere.io",
                    username="newuser2",
                    full_name="Dup",
                    password="Password123",
                ),
            )

        tokens = auth.login(
            session,
            LoginRequest(email="newuser@datasphere.io", password="Password123"),
        )
        assert tokens.access_token
        assert tokens.refresh_token

        refreshed = auth.refresh_access_token(session, tokens.refresh_token)
        assert refreshed.access_token

        auth.logout(session, tokens.refresh_token)
        with pytest.raises(AuthenticationError, match="revoked"):
            auth.refresh_access_token(session, tokens.refresh_token)


def test_login_lockout_after_failed_attempts(test_settings: Settings) -> None:
    """Repeated failed logins should lock the account temporarily."""
    test_settings.max_login_attempts = 3
    db = DatabaseManager(test_settings)
    db.create_all()
    auth = AuthService(test_settings)

    with db.session_scope() as session:
        seed_database(session)
        for _ in range(3):
            with pytest.raises(AuthenticationError):
                auth.login(
                    session,
                    LoginRequest(email="analyst@datasphere.io", password="WrongPassword1"),
                )

        with pytest.raises(AuthenticationError, match="temporarily locked"):
            auth.login(
                session,
                LoginRequest(email="analyst@datasphere.io", password="Analyst@12345"),
            )


def test_create_api_key(test_settings: Settings) -> None:
    """Authenticated users should be able to generate local API keys."""
    db = DatabaseManager(test_settings)
    db.create_all()
    auth = AuthService(test_settings)

    with db.session_scope() as session:
        seed_database(session)
        tokens = auth.login(
            session,
            LoginRequest(email="admin@datasphere.io", password="Admin@12345"),
        )
        from datasphere.database.models import User

        user = session.get(User, tokens.user_id)
        assert user is not None
        api_key = auth.create_api_key(session, user, "CI Pipeline Key")
        assert api_key.raw_key is not None
        assert api_key.raw_key.startswith("ds_live_")
