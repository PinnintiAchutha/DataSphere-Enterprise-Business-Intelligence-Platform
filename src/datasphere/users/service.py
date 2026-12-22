"""User management service with tenant isolation and password policy enforcement."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from datasphere.core.exceptions import ConflictError, NotFoundError, ValidationError
from datasphere.database.models import User
from datasphere.security.hashing import PasswordHasher
from datasphere.users.schemas import UserCreate, UserUpdate


class UserService:
    """Manages enterprise users within a tenant."""

    def __init__(self) -> None:
        self._hasher = PasswordHasher()

    def list_users(self, session: Session, tenant_id: str) -> list[User]:
        """Return all users belonging to a tenant."""
        return list(
            session.scalars(
                select(User).where(User.tenant_id == tenant_id).order_by(User.created_at.desc())
            ).all()
        )

    def get_user(self, session: Session, tenant_id: str, user_id: str) -> User:
        """Fetch a single user scoped to a tenant."""
        user = session.scalar(
            select(User).where(User.id == user_id, User.tenant_id == tenant_id)
        )
        if user is None:
            raise NotFoundError(f"User '{user_id}' not found.")
        return user

    def create_user(self, session: Session, tenant_id: str, payload: UserCreate) -> User:
        """Create a new user in the given tenant."""
        self._hasher.validate_strength(payload.password)
        existing = session.scalar(select(User).where(User.email == payload.email.lower()))
        if existing is not None:
            raise ConflictError("Email is already registered.")
        user = User(
            tenant_id=tenant_id,
            email=payload.email.lower(),
            username=payload.username,
            full_name=payload.full_name,
            hashed_password=self._hasher.hash_password(payload.password),
            role=payload.role.value,
            department=payload.department,
        )
        session.add(user)
        session.flush()
        return user

    def update_user(
        self, session: Session, tenant_id: str, user_id: str, payload: UserUpdate
    ) -> User:
        """Update user profile, role, active status, or preferences."""
        user = self.get_user(session, tenant_id, user_id)
        if payload.full_name is not None:
            user.full_name = payload.full_name
        if payload.department is not None:
            user.department = payload.department
        if payload.role is not None:
            user.role = payload.role.value
        if payload.is_active is not None:
            user.is_active = payload.is_active
        if payload.preferences_json is not None:
            user.preferences_json = payload.preferences_json
        session.flush()
        return user

    def change_password(
        self,
        session: Session,
        tenant_id: str,
        user_id: str,
        current_password: str,
        new_password: str,
    ) -> None:
        """Verify current password and update to a new strong password."""
        user = self.get_user(session, tenant_id, user_id)
        if not self._hasher.verify_password(current_password, user.hashed_password):
            raise ValidationError("Current password is incorrect.")
        self._hasher.validate_strength(new_password)
        user.hashed_password = self._hasher.hash_password(new_password)
        session.flush()
