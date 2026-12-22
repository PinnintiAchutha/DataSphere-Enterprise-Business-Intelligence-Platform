"""Unit tests for UserService."""

import pytest

from datasphere.core.config import Settings
from datasphere.core.constants import UserRole
from datasphere.core.exceptions import NotFoundError, ValidationError
from datasphere.database.seed import seed_database
from datasphere.database.session import DatabaseManager
from datasphere.users.schemas import UserCreate, UserUpdate
from datasphere.users.service import UserService


def test_user_crud_and_password_change(test_settings: Settings) -> None:
    """UserService should list, create, update, and change passwords with tenant isolation."""
    db = DatabaseManager(test_settings)
    db.create_all()
    svc = UserService()

    with db.session_scope() as session:
        seed = seed_database(session)
        tid = seed["tenant_id"]

        initial = svc.list_users(session, tid)
        assert len(initial) == 3

        created = svc.create_user(
            session,
            tid,
            UserCreate(
                email="engineer@datasphere.io",
                username="dataeng",
                full_name="Data Engineer",
                password="Engineer123",
                role=UserRole.DATA_ENGINEER,
                department="Data Platform",
            ),
        )
        assert created.role == "data_engineer"

        updated = svc.update_user(
            session, tid, created.id, UserUpdate(department="Cloud Data", is_active=True)
        )
        assert updated.department == "Cloud Data"

        with pytest.raises(ValidationError):
            svc.change_password(session, tid, created.id, "WrongOld1", "NewStrong123")
        svc.change_password(session, tid, created.id, "Engineer123", "NewStrong123")

        with pytest.raises(NotFoundError):
            svc.get_user(session, "other-tenant-id", created.id)
