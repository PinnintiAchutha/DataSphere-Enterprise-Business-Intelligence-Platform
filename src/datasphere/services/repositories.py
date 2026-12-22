"""Generic and domain-specific SQLAlchemy 2.0 repositories with tenant isolation."""

from typing import Generic, TypeVar

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from datasphere.core.exceptions import NotFoundError
from datasphere.database.models import (
    AuditLog,
    Dashboard,
    Dataset,
    EtlPipeline,
    KpiDefinition,
)

ModelT = TypeVar("ModelT")


class BaseRepository(Generic[ModelT]):
    """Generic tenant-scoped repository providing CRUD and pagination."""

    def __init__(self, model_cls: type[ModelT]) -> None:
        self._model = model_cls

    def get(self, session: Session, tenant_id: str, entity_id: str) -> ModelT:
        """Fetch a single entity by ID within a tenant or raise NotFoundError."""
        stmt = select(self._model).where(
            self._model.id == entity_id,  # type: ignore[attr-defined]
            self._model.tenant_id == tenant_id,  # type: ignore[attr-defined]
        )
        obj = session.scalar(stmt)
        if obj is None:
            raise NotFoundError(f"{self._model.__name__} '{entity_id}' not found.")
        return obj

    def list_paginated(
        self, session: Session, tenant_id: str, *, page: int = 1, page_size: int = 25
    ) -> tuple[list[ModelT], int]:
        """Return (items, total_count) for a tenant."""
        base_stmt = select(self._model).where(
            self._model.tenant_id == tenant_id  # type: ignore[attr-defined]
        )
        total = session.scalar(
            select(func.count()).select_from(base_stmt.subquery())
        ) or 0
        offset = max(0, (page - 1) * page_size)
        items = list(
            session.scalars(base_stmt.offset(offset).limit(page_size)).all()
        )
        return items, int(total)

    def delete(self, session: Session, tenant_id: str, entity_id: str) -> None:
        """Delete a tenant-scoped entity."""
        obj = self.get(session, tenant_id, entity_id)
        session.delete(obj)
        session.flush()


class DatasetRepository(BaseRepository[Dataset]):
    """Repository for Dataset records."""

    def __init__(self) -> None:
        super().__init__(Dataset)

    def list_by_workspace(
        self, session: Session, tenant_id: str, workspace_id: str
    ) -> list[Dataset]:
        """List datasets belonging to a specific workspace."""
        return list(
            session.scalars(
                select(Dataset).where(
                    Dataset.tenant_id == tenant_id,
                    Dataset.workspace_id == workspace_id,
                )
            ).all()
        )


class DashboardRepository(BaseRepository[Dashboard]):
    """Repository for Dashboard records."""

    def __init__(self) -> None:
        super().__init__(Dashboard)


class PipelineRepository(BaseRepository[EtlPipeline]):
    """Repository for EtlPipeline records."""

    def __init__(self) -> None:
        super().__init__(EtlPipeline)


class KpiRepository(BaseRepository[KpiDefinition]):
    """Repository for KpiDefinition records."""

    def __init__(self) -> None:
        super().__init__(KpiDefinition)


class AuditRepository(BaseRepository[AuditLog]):
    """Repository for AuditLog records."""

    def __init__(self) -> None:
        super().__init__(AuditLog)
