"""Tests for RBAC policy matrix and sliding-window rate limiter."""

import pytest

from datasphere.core.constants import Permission, UserRole
from datasphere.core.exceptions import AuthorizationError, RateLimitError
from datasphere.security.rate_limiter import SlidingWindowRateLimiter
from datasphere.security.rbac import RBACPolicy, require_permissions


def test_rbac_role_permissions() -> None:
    """RBACPolicy should grant appropriate permissions per enterprise role."""
    assert RBACPolicy.has_permission(UserRole.SUPER_ADMIN, Permission.ADMIN_SETTINGS)
    assert RBACPolicy.has_permission(UserRole.BI_ANALYST, Permission.ANALYTICS_RUN)
    assert not RBACPolicy.has_permission(UserRole.VIEWER, Permission.DATASETS_WRITE)
    assert RBACPolicy.get_permissions("unknown_role") == frozenset()


def test_require_permissions_raises_on_missing() -> None:
    """require_permissions should raise AuthorizationError with missing list."""
    require_permissions(UserRole.EXECUTIVE, [Permission.DASHBOARDS_READ, Permission.REPORTS_GENERATE])
    with pytest.raises(AuthorizationError) as exc_info:
        require_permissions(UserRole.VIEWER, [Permission.DATASETS_DELETE])
    assert "datasets:delete" in exc_info.value.details["missing_permissions"]


def test_sliding_window_rate_limiter() -> None:
    """Rate limiter should block requests once window quota is exhausted."""
    limiter = SlidingWindowRateLimiter(max_requests=3, window_seconds=60)
    assert limiter.check("10.0.0.1") == 2
    assert limiter.check("10.0.0.1") == 1
    assert limiter.check("10.0.0.1") == 0
    with pytest.raises(RateLimitError):
        limiter.check("10.0.0.1")
    limiter.reset("10.0.0.1")
    assert limiter.check("10.0.0.1") == 2
