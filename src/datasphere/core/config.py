"""Application configuration management using Pydantic Settings.

All configuration works out-of-the-box with zero external API keys.
"""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized configuration for DataSphere Enterprise BI Platform."""

    model_config = SettingsConfigDict(
        env_prefix="DATASPHERE_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Application
    app_name: str = Field(default="DataSphere", description="Application display name")
    app_version: str = Field(default="1.0.0", description="Semantic version")
    app_env: Literal["development", "testing", "staging", "production"] = Field(
        default="development"
    )
    debug: bool = Field(default=False)
    host: str = Field(default="127.0.0.1")
    port: int = Field(default=8000, ge=1, le=65535)
    api_prefix: str = Field(default="/api/v1")

    # Database (SQLite default; PostgreSQL supported)
    database_url: str = Field(default="sqlite:///./datasphere.db")
    db_echo: bool = Field(default=False)
    db_pool_size: int = Field(default=10, ge=1, le=100)
    db_max_overflow: int = Field(default=20, ge=0, le=100)

    # Optional Local Redis Cache
    redis_enabled: bool = Field(default=False)
    redis_url: str = Field(default="redis://localhost:6379/0")
    cache_default_ttl_seconds: int = Field(default=300, ge=1)

    # Security & JWT
    secret_key: str = Field(
        default="datasphere-local-dev-secret-key-change-in-production-2026"
    )
    jwt_algorithm: str = Field(default="HS256")
    access_token_expire_minutes: int = Field(default=60, ge=5, le=1440)
    refresh_token_expire_days: int = Field(default=7, ge=1, le=90)
    password_min_length: int = Field(default=8, ge=6, le=128)
    max_login_attempts: int = Field(default=5, ge=1, le=20)
    lockout_minutes: int = Field(default=15, ge=1, le=1440)
    rate_limit_requests_per_minute: int = Field(default=120, ge=10, le=10000)

    # Local Filesystem Directories
    data_dir: Path = Field(default=Path("./data"))
    upload_dir: Path = Field(default=Path("./data/uploads"))
    export_dir: Path = Field(default=Path("./data/exports"))
    warehouse_dir: Path = Field(default=Path("./data/warehouse"))
    max_upload_size_mb: int = Field(default=100, ge=1, le=2048)

    # Pagination & Query Limits
    default_page_size: int = Field(default=25, ge=1, le=500)
    max_page_size: int = Field(default=200, ge=10, le=2000)
    query_row_limit: int = Field(default=10000, ge=100, le=100000)

    # Frontend / CORS
    api_base_url: str = Field(default="http://127.0.0.1:8000/api/v1")
    cors_origins: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:8501",
            "http://127.0.0.1:8501",
            "http://localhost:3000",
        ]
    )

    # Logging
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO"
    )
    log_json: bool = Field(default=False)

    @field_validator("secret_key")
    @classmethod
    def validate_secret_key(cls, v: str) -> str:
        """Ensure secret key has sufficient length for HMAC-SHA256."""
        if len(v) < 16:
            raise ValueError("secret_key must be at least 16 characters long")
        return v

    def ensure_directories(self) -> None:
        """Create required local storage directories if they do not exist."""
        for directory in (
            self.data_dir,
            self.upload_dir,
            self.export_dir,
            self.warehouse_dir,
        ):
            directory.mkdir(parents=True, exist_ok=True)

    @property
    def is_sqlite(self) -> bool:
        """Return True when using SQLite as the database backend."""
        return self.database_url.startswith("sqlite")

    @property
    def max_upload_size_bytes(self) -> int:
        """Return maximum allowed upload size in bytes."""
        return self.max_upload_size_mb * 1024 * 1024


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application Settings instance."""
    settings = Settings()
    settings.ensure_directories()
    return settings
