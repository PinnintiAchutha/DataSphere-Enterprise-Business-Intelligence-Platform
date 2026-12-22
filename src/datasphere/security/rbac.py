"""Role-Based Access Control (RBAC) policy matrix and enforcement helpers."""

from collections.abc import Iterable

from datasphere.core.constants import Permission, UserRole
from datasphere.core.exceptions import AuthorizationError

ROLE_PERMISSIONS: dict[UserRole, frozenset[Permission]] = {
    UserRole.SUPER_ADMIN: frozenset(Permission),
    UserRole.ORG_ADMIN: frozenset(
        {
            Permission.USERS_READ,
            Permission.USERS_WRITE,
            Permission.USERS_DELETE,
            Permission.TENANTS_READ,
            Permission.TENANTS_WRITE,
            Permission.WORKSPACES_READ,
            Permission.WORKSPACES_WRITE,
            Permission.DATASETS_READ,
            Permission.DATASETS_WRITE,
            Permission.DATASETS_DELETE,
            Permission.DATASETS_EXPORT,
            Permission.ANALYTICS_RUN,
            Permission.ML_TRAIN,
            Permission.ML_PREDICT,
            Permission.ETL_READ,
            Permission.ETL_WRITE,
            Permission.ETL_EXECUTE,
            Permission.DASHBOARDS_READ,
            Permission.DASHBOARDS_WRITE,
            Permission.REPORTS_READ,
            Permission.REPORTS_GENERATE,
            Permission.GOVERNANCE_READ,
            Permission.GOVERNANCE_WRITE,
            Permission.AUDIT_READ,
            Permission.ADMIN_SETTINGS,
        }
    ),
    UserRole.DATA_ENGINEER: frozenset(
        {
            Permission.WORKSPACES_READ,
            Permission.DATASETS_READ,
            Permission.DATASETS_WRITE,
            Permission.DATASETS_DELETE,
            Permission.DATASETS_EXPORT,
            Permission.ANALYTICS_RUN,
            Permission.ETL_READ,
            Permission.ETL_WRITE,
            Permission.ETL_EXECUTE,
            Permission.GOVERNANCE_READ,
            Permission.GOVERNANCE_WRITE,
            Permission.DASHBOARDS_READ,
        }
    ),
    UserRole.BI_ANALYST: frozenset(
        {
            Permission.WORKSPACES_READ,
            Permission.DATASETS_READ,
            Permission.DATASETS_WRITE,
            Permission.DATASETS_EXPORT,
            Permission.ANALYTICS_RUN,
            Permission.ML_TRAIN,
            Permission.ML_PREDICT,
            Permission.ETL_READ,
            Permission.DASHBOARDS_READ,
            Permission.DASHBOARDS_WRITE,
            Permission.REPORTS_READ,
            Permission.REPORTS_GENERATE,
            Permission.GOVERNANCE_READ,
        }
    ),
    UserRole.EXECUTIVE: frozenset(
        {
            Permission.WORKSPACES_READ,
            Permission.DATASETS_READ,
            Permission.DATASETS_EXPORT,
            Permission.ANALYTICS_RUN,
            Permission.ML_PREDICT,
            Permission.DASHBOARDS_READ,
            Permission.REPORTS_READ,
            Permission.REPORTS_GENERATE,
        }
    ),
    UserRole.VIEWER: frozenset(
        {
            Permission.WORKSPACES_READ,
            Permission.DATASETS_READ,
            Permission.DASHBOARDS_READ,
            Permission.REPORTS_READ,
        }
    ),
}


class RBACPolicy:
    """Evaluates role permissions and enforces access control decisions."""

    @staticmethod
    def get_permissions(role: str | UserRole) -> frozenset[Permission]:
        """Return the permission set granted to a role."""
        try:
            enum_role = UserRole(role)
        except ValueError:
            return frozenset()
        return ROLE_PERMISSIONS.get(enum_role, frozenset())

    @classmethod
    def has_permission(cls, role: str | UserRole, permission: Permission) -> bool:
        """Check whether a role grants a single permission."""
        return permission in cls.get_permissions(role)

    @classmethod
    def has_all_permissions(
        cls, role: str | UserRole, permissions: Iterable[Permission]
    ) -> bool:
        """Check whether a role grants all specified permissions."""
        granted = cls.get_permissions(role)
        return all(perm in granted for perm in permissions)


def require_permissions(
    role: str | UserRole, required: Iterable[Permission]
) -> None:
    """Raise AuthorizationError if the role lacks any required permission."""
    granted = RBACPolicy.get_permissions(role)
    missing = [perm.value for perm in required if perm not in granted]
    if missing:
        raise AuthorizationError(
            "Insufficient permissions for this operation.",
            details={"missing_permissions": missing, "role": str(role)},
        )
