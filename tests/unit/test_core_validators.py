"""Unit tests for core validators."""

from datetime import date

import pytest

from datasphere.core.exceptions import ValidationError
from datasphere.core.validators import validate_date_range, validate_slug


def test_validate_slug_and_date_range() -> None:
    """Validators should accept valid slugs/ranges and reject invalid ones."""
    assert validate_slug("datasphere-corp-01") == "datasphere-corp-01"
    with pytest.raises(ValidationError):
        validate_slug("Invalid_Slug!")

    s, e = validate_date_range(date(2026, 1, 1), date(2026, 12, 31))
    assert s < e
    with pytest.raises(ValidationError):
        validate_date_range(date(2026, 12, 31), date(2026, 1, 1))
