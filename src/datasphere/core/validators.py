"""Shared domain validators for slugs, emails, identifiers, and date ranges."""

import re
from datetime import date

from datasphere.core.exceptions import ValidationError

_SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def validate_slug(value: str) -> str:
    """Validate lowercase hyphenated slug."""
    if not _SLUG_RE.match(value):
        raise ValidationError(
            f"Invalid slug '{value}'. Use lowercase alphanumeric characters and hyphens."
        )
    return value


def validate_date_range(start_date: date, end_date: date) -> tuple[date, date]:
    """Ensure start_date <= end_date."""
    if start_date > end_date:
        raise ValidationError("start_date cannot be after end_date.")
    return start_date, end_date
