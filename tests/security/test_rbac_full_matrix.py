"""Comprehensive parametrized RBAC permission matrix and security tests."""

import pytest

from datasphere.core.constants import Permission, UserRole
from datasphere.core.exceptions import AuthorizationError
from datasphere.security.rbac import RBACPolicy, require_permissions


@pytest.mark.parametrize("permission", list(Permission))
def test_super_admin_has_every_permission(permission: Permission) -> None:
    """SUPER_ADMIN must have every single permission in the system."""
    assert RBACPolicy.has_permission(UserRole.SUPER_ADMIN, permission) is True


@pytest.mark.parametrize(
    ("role", "allowed", "denied"),
    [
        (
            UserRole.VIEWER,
            [Permission.DATASETS_READ, Permission.DASHBOARDS_READ, Permission.REPORTS_READ],
            [Permission.DATASETS_WRITE, Permission.USERS_DELETE, Permission.ADMIN_SETTINGS],
        ),
        (
            UserRole.EXECUTIVE,
            [Permission.ANALYTICS_RUN, Permission.ML_PREDICT, Permission.REPORTS_GENERATE],
            [Permission.ETL_WRITE, Permission.USERS_WRITE, Permission.ADMIN_SETTINGS],
        ),
        (
            UserRole.DATA_ENGINEER,
            [Permission.ETL_EXECUTE, Permission.DATASETS_WRITE, Permission.GOVERNANCE_WRITE],
            [Permission.USERS_DELETE, Permission.ADMIN_SETTINGS, Permission.ML_TRAIN],
        ),
        (
            UserRole.BI_ANALYST,
            [Permission.ANALYTICS_RUN, Permission.ML_TRAIN, Permission.DASHBOARDS_WRITE],
            [Permission.ETL_EXECUTE, Permission.USERS_WRITE, Permission.ADMIN_SETTINGS],
        ),
        (
            UserRole.ORG_ADMIN,
            [Permission.USERS_WRITE, Permission.TENANTS_WRITE, Permission.ADMIN_SETTINGS],
            [],
        ),
    ],
)
def test_role_permission_boundaries(
    role: UserRole,
    allowed: list[Permission],
    denied: list[Permission],
) -> None:
    """Each enterprise role must grant its allowed permissions and deny restricted ones."""
    for perm in allowed:
        assert RBACPolicy.has_permission(role, perm) is True
    for perm in denied:
        assert RBACPolicy.has_permission(role, perm) is False
        with pytest.raises(AuthorizationError):
            require_permissions(role, [perm])
