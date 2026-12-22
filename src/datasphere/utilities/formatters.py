"""Formatting, fiscal calendar, and cron validation utilities."""

from datetime import date, datetime
import re

_CRON_PART_RE = re.compile(r"^(\*|\d+|\*/\d+|\d+-\d+|\d+(,\d+)*)$")


def format_currency(amount: float, symbol: str = "$", decimals: int = 2) -> str:
    """Format a numeric amount as localized currency string."""
    if amount < 0:
        return f"-{symbol}{abs(amount):,.{decimals}f}"
    return f"{symbol}{amount:,.{decimals}f}"


def format_percentage(value: float, decimals: int = 1) -> str:
    """Format a percentage value with % suffix."""
    return f"{value:.{decimals}f}%"


def compact_number(value: float) -> str:
    """Format large numbers with K, M, B suffixes."""
    abs_v = abs(value)
    sign = "-" if value < 0 else ""
    if abs_v >= 1_000_000_000:
        return f"{sign}{abs_v / 1_000_000_000:.2f}B"
    if abs_v >= 1_000_000:
        return f"{sign}{abs_v / 1_000_000:.2f}M"
    if abs_v >= 1_000:
        return f"{sign}{abs_v / 1_000:.1f}K"
    return f"{sign}{abs_v:.0f}"


def fiscal_quarter(dt: date | datetime, fiscal_start_month: int = 1) -> str:
    """Compute fiscal quarter label (e.g., 'FY2026-Q2') for a date."""
    offset_month = ((dt.month - fiscal_start_month) % 12) + 1
    quarter = ((offset_month - 1) // 3) + 1
    fiscal_year = dt.year if dt.month >= fiscal_start_month else dt.year - 1
    return f"FY{fiscal_year}-Q{quarter}"


def is_valid_cron_expression(expr: str) -> bool:
    """Validate standard 5-field cron expression syntax."""
    parts = expr.strip().split()
    if len(parts) != 5:
        return False
    return all(bool(_CRON_PART_RE.match(p)) for p in parts)
