"""Input sanitization and SQL identifier validation for BI queries and uploads."""

import re
from pathlib import Path

from datasphere.core.exceptions import ValidationError

_SQL_IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,63}$")
_DANGEROUS_SQL_RE = re.compile(
    r"\b(DROP|TRUNCATE|ALTER|EXEC|EXECUTE|ATTACH|DETACH|PRAGMA|GRANT|REVOKE)\b",
    re.IGNORECASE,
)


class InputSanitizer:
    """Sanitizes filenames, identifiers, and user-supplied query expressions."""

    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """Strip path traversal and unsafe characters from uploaded filenames."""
        base = Path(filename).name
        cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base).strip("._")
        if not cleaned:
            raise ValidationError("Invalid or empty filename.")
        return cleaned

    @staticmethod
    def validate_identifier(identifier: str) -> str:
        """Ensure a column or table identifier is safe for dynamic BI queries."""
        if not _SQL_IDENTIFIER_RE.match(identifier):
            raise ValidationError(
                f"Invalid identifier '{identifier}'. Use alphanumeric and underscore characters only."
            )
        return identifier

    @staticmethod
    def assert_safe_read_only_sql(expression: str) -> str:
        """Reject DDL/DCL statements in user-defined BI filter or formula expressions."""
        if ";" in expression or "--" in expression or "/*" in expression:
            raise ValidationError("Query expression contains disallowed SQL tokens.")
        if _DANGEROUS_SQL_RE.search(expression):
            raise ValidationError("Query expression contains forbidden SQL keywords.")
        return expression.strip()

    @staticmethod
    def mask_sensitive_value(value: str, visible_chars: int = 4) -> str:
        """Mask secrets or PII for safe logging and UI display."""
        if len(value) <= visible_chars:
            return "*" * len(value)
        return "*" * (len(value) - visible_chars) + value[-visible_chars:]
