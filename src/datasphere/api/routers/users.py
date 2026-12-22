"""User Management API router."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from datasphere.auth.dependencies import get_current_user, require_permission_dep
from datasphere.core.constants import Permission
from datasphere.database.models import User
from datasphere.database.session import get_db_session
from datasphere.users.schemas import UserCreate, UserOut, UserUpdate
from datasphere.users.service import UserService

router = APIRouter(prefix="/users", tags=["Users"])


class PasswordChangeRequest(BaseModel):
    """Password change payload."""

    current_password: str
    new_password: str = Field(min_length=8)


@router.get("", response_model=list[UserOut])
def list_users(
    current_user: User = Depends(require_permission_dep(Permission.USERS_READ)),
    session: Session = Depends(get_db_session),
) -> list[User]:
    """List users in the current user's tenant."""
    return UserService().list_users(session, current_user.tenant_id)


@router.post("", response_model=UserOut, status_code=201)
def create_user(
    payload: UserCreate,
    current_user: User = Depends(require_permission_dep(Permission.USERS_WRITE)),
    session: Session = Depends(get_db_session),
) -> User:
    """Create a new user inside the current tenant."""
    return UserService().create_user(session, current_user.tenant_id, payload)


@router.patch("/{user_id}", response_model=UserOut)
def update_user(
    user_id: str,
    payload: UserUpdate,
    current_user: User = Depends(require_permission_dep(Permission.USERS_WRITE)),
    session: Session = Depends(get_db_session),
) -> User:
    """Update a user's role, department, or status."""
    return UserService().update_user(session, current_user.tenant_id, user_id, payload)


@router.post("/me/change-password", status_code=204)
def change_my_password(
    payload: PasswordChangeRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> None:
    """Change the authenticated user's password."""
    UserService().change_password(
        session,
        current_user.tenant_id,
        current_user.id,
        payload.current_password,
        payload.new_password,
    )
