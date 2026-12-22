"""Structured domain exception hierarchy for DataSphere."""

from typing import Any


class DataSphereError(Exception):
    """Base exception for all DataSphere domain errors."""

    status_code: int = 500
    error_code: str = "INTERNAL_ERROR"

    def __init__(
        self,
        message: str = "An unexpected internal error occurred.",
        *,
        status_code: int | None = None,
        error_code: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        if status_code is not None:
            self.status_code = status_code
        if error_code is not None:
            self.error_code = error_code
        self.details = details or {}

    def to_dict(self) -> dict[str, Any]:
        """Serialize error into a consistent API error payload."""
        return {
            "error": {
                "code": self.error_code,
                "message": self.message,
                "details": self.details,
            }
        }


class AuthenticationError(DataSphereError):
    """Raised when credentials or tokens are missing, expired, or invalid."""

    status_code = 401
    error_code = "AUTHENTICATION_FAILED"


class AuthorizationError(DataSphereError):
    """Raised when an authenticated user lacks required permissions."""

    status_code = 403
    error_code = "FORBIDDEN"


class NotFoundError(DataSphereError):
    """Raised when a requested resource cannot be found."""

    status_code = 404
    error_code = "NOT_FOUND"


class ConflictError(DataSphereError):
    """Raised on duplicate or conflicting resource state."""

    status_code = 409
    error_code = "CONFLICT"


class ValidationError(DataSphereError):
    """Raised when input data or parameters fail business validation."""

    status_code = 422
    error_code = "VALIDATION_ERROR"


class DataProcessingError(DataSphereError):
    """Raised when dataset parsing, cleaning, or transformation fails."""

    status_code = 400
    error_code = "DATA_PROCESSING_ERROR"


class DataQualityError(DataSphereError):
    """Raised when a dataset violates critical data quality rules."""

    status_code = 422
    error_code = "DATA_QUALITY_ERROR"


class RateLimitError(DataSphereError):
    """Raised when a client exceeds configured rate limits."""

    status_code = 429
    error_code = "RATE_LIMIT_EXCEEDED"
