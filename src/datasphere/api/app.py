"""FastAPI application factory, middleware, exception handlers, and v1 router mounting."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from datasphere.api.routers.analytics import router as analytics_router
from datasphere.api.routers.auth import router as auth_router
from datasphere.api.routers.datasets import router as datasets_router
from datasphere.api.routers.etl import router as etl_router
from datasphere.api.routers.ml_bi_reports import bi_router, ml_router, reports_router
from datasphere.api.routers.tenants_admin import admin_router, tenants_router
from datasphere.api.routers.users import router as users_router
from datasphere.core.config import Settings, get_settings
from datasphere.core.exceptions import DataSphereError
from datasphere.core.health import ComponentHealth, HealthRegistry
from datasphere.core.logging import configure_logging
from datasphere.database.seed import seed_database
from datasphere.database.session import get_db_manager


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the DataSphere FastAPI application."""
    cfg = settings or get_settings()
    configure_logging(level=cfg.log_level, use_json=cfg.log_json)
    db_mgr = get_db_manager(cfg)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
        cfg.ensure_directories()
        db_mgr.create_all()
        with db_mgr.session_scope() as session:
            seed_database(session)
        yield

    app = FastAPI(
        title=f"{cfg.app_name} Enterprise BI API",
        version=cfg.app_version,
        description="Enterprise Business Intelligence, Data Engineering, and Local ML Platform (Zero External API Keys).",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(DataSphereError)
    async def datasphere_error_handler(_request: Request, exc: DataSphereError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content=exc.to_dict())

    health_registry = HealthRegistry()
    health_registry.register(
        "database",
        lambda: ComponentHealth(
            name="database",
            healthy=db_mgr.ping(),
            details={"backend": "sqlite" if cfg.is_sqlite else "postgresql"},
        ),
    )

    @app.get("/health", tags=["Health"])
    def health_check() -> dict:
        """Liveness & readiness health check."""
        return health_registry.run_all()

    for router in (
        auth_router,
        users_router,
        tenants_router,
        admin_router,
        datasets_router,
        etl_router,
        analytics_router,
        ml_router,
        bi_router,
        reports_router,
    ):
        app.include_router(router, prefix=cfg.api_prefix)

    return app
