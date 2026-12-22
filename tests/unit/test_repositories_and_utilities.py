"""Unit tests for Repositories and Formatting/Calendar/Cron Utilities."""

from datetime import date

import pytest

from datasphere.core.config import Settings
from datasphere.core.exceptions import NotFoundError
from datasphere.database.seed import seed_database
from datasphere.database.session import DatabaseManager
from datasphere.services import DashboardRepository, KpiRepository
from datasphere.utilities import (
    compact_number,
    fiscal_quarter,
    format_currency,
    format_percentage,
    is_valid_cron_expression,
)


def test_repositories_paginated_and_tenant_isolation(test_settings: Settings) -> None:
    """Repositories should paginate and enforce tenant isolation."""
    db = DatabaseManager(test_settings)
    db.create_all()
    dash_repo = DashboardRepository()
    kpi_repo = KpiRepository()

    with db.session_scope() as session:
        seed = seed_database(session)
        tid = seed["tenant_id"]
        dashes, total = dash_repo.list_paginated(session, tid, page=1, page_size=10)
        assert total == 1
        assert len(dashes) == 1

        kpis, kpi_total = kpi_repo.list_paginated(session, tid)
        assert kpi_total == 2
        assert dash_repo.get(session, tid, dashes[0].id).name == "Executive Overview"

        with pytest.raises(NotFoundError):
            dash_repo.get(session, "wrong-tenant", dashes[0].id)


def test_utilities_formatters_and_cron() -> None:
    """Formatters, fiscal quarters, and cron validator should return expected strings."""
    assert format_currency(12345.678) == "$12,345.68"
    assert format_currency(-500.0) == "-$500.00"
    assert format_percentage(87.456, decimals=1) == "87.5%"
    assert compact_number(2_500_000) == "2.50M"
    assert compact_number(15_400) == "15.4K"
    assert fiscal_quarter(date(2026, 5, 15)) == "FY2026-Q2"
    assert fiscal_quarter(date(2026, 2, 1), fiscal_start_month=4) == "FY2025-Q4"
    assert is_valid_cron_expression("0 8 * * 1") is True
    assert is_valid_cron_expression("invalid cron") is False
