"""Service for multi-tenant organization and workspace management."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from datasphere.core.exceptions import ConflictError, NotFoundError, ValidationError
from datasphere.database.models import Dataset, Tenant, User, Workspace
from datasphere.tenants.schemas import TenantCreate, WorkspaceCreate


class TenantService:
    """Manages tenants, workspaces, and tenant resource quotas."""

    def list_tenants(self, session: Session) -> list[Tenant]:
        """List all registered tenants."""
        return list(session.scalars(select(Tenant).order_by(Tenant.name)).all())

    def get_tenant(self, session: Session, tenant_id: str) -> Tenant:
        """Fetch a tenant by ID."""
        tenant = session.get(Tenant, tenant_id)
        if tenant is None:
            raise NotFoundError(f"Tenant '{tenant_id}' not found.")
        return tenant

    def create_tenant(self, session: Session, payload: TenantCreate) -> Tenant:
        """Create a tenant and its default workspace."""
        existing = session.scalar(select(Tenant).where(Tenant.slug == payload.slug))
        if existing is not None:
            raise ConflictError(f"Tenant slug '{payload.slug}' already exists.")

        tenant = Tenant(
            name=payload.name,
            slug=payload.slug,
            industry=payload.industry,
            plan_tier=payload.plan_tier,
            max_users=payload.max_users,
            max_datasets=payload.max_datasets,
        )
        session.add(tenant)
        session.flush()

        session.add(
            Workspace(
                tenant_id=tenant.id,
                name="Default Workspace",
                slug="default",
                description="Auto-provisioned default BI workspace",
                is_default=True,
            )
        )
        session.flush()
        return tenant

    def list_workspaces(self, session: Session, tenant_id: str) -> list[Workspace]:
        """List active workspaces for a tenant."""
        return list(
            session.scalars(
                select(Workspace)
                .where(Workspace.tenant_id == tenant_id, Workspace.is_active.is_(True))
                .order_by(Workspace.is_default.desc(), Workspace.name)
            ).all()
        )

    def create_workspace(
        self, session: Session, tenant_id: str, payload: WorkspaceCreate
    ) -> Workspace:
        """Create a new workspace inside a tenant."""
        self.get_tenant(session, tenant_id)
        existing = session.scalar(
            select(Workspace).where(
                Workspace.tenant_id == tenant_id, Workspace.slug == payload.slug
            )
        )
        if existing is not None:
            raise ConflictError(f"Workspace slug '{payload.slug}' already exists.")

        ws = Workspace(
            tenant_id=tenant_id,
            name=payload.name,
            slug=payload.slug,
            description=payload.description,
            is_default=payload.is_default,
        )
        session.add(ws)
        session.flush()
        return ws

    def get_quota_usage(self, session: Session, tenant_id: str) -> dict[str, int]:
        """Return current user and dataset counts against tenant quotas."""
        tenant = self.get_tenant(session, tenant_id)
        user_count = session.scalar(
            select(func.count(User.id)).where(User.tenant_id == tenant_id)
        ) or 0
        dataset_count = session.scalar(
            select(func.count(Dataset.id)).where(Dataset.tenant_id == tenant_id)
        ) or 0
        return {
            "users_used": int(user_count),
            "users_limit": tenant.max_users,
            "datasets_used": int(dataset_count),
            "datasets_limit": tenant.max_datasets,
        }

    def check_dataset_quota(self, session: Session, tenant_id: str) -> None:
        """Raise ValidationError if tenant has reached its dataset limit."""
        usage = self.get_quota_usage(session, tenant_id)
        if usage["datasets_used"] >= usage["datasets_limit"]:
            raise ValidationError("Tenant dataset quota exceeded.")
