"""Multi-tenant data isolation tests across Users, Workspaces, Datasets, Pipelines, and Dashboards."""

import pytest

from datasphere.bi import DashboardService
from datasphere.core.config import Settings
from datasphere.core.exceptions import NotFoundError
from datasphere.database.session import DatabaseManager
from datasphere.datasets.sample_generator import SampleDatasetGenerator
from datasphere.datasets.service import DatasetService
from datasphere.etl.pipeline import EtlPipelineService
from datasphere.tenants.schemas import TenantCreate, WorkspaceCreate
from datasphere.tenants.service import TenantService
from datasphere.users.service import UserService


def test_strict_tenant_isolation_across_services(test_settings: Settings) -> None:
    """Resources created in Tenant A must never be readable or mutable from Tenant B."""
    db = DatabaseManager(test_settings)
    db.create_all()
    tenant_svc = TenantService()
    ds_svc = DatasetService(test_settings)
    etl_svc = EtlPipelineService(ds_svc)
    dash_svc = DashboardService()
    user_svc = UserService()

    with db.session_scope() as session:
        t_a = tenant_svc.create_tenant(
            session, TenantCreate(name="Alpha Corp", slug="alpha-corp")
        )
        t_b = tenant_svc.create_tenant(
            session, TenantCreate(name="Beta Corp", slug="beta-corp")
        )
        ws_a = tenant_svc.create_workspace(
            session, t_a.id, WorkspaceCreate(name="Alpha BI", slug="alpha-bi")
        )

        df = SampleDatasetGenerator.generate_sales_dataset(rows=10)
        ds_a = ds_svc.register_dataframe(
            session,
            tenant_id=t_a.id,
            workspace_id=ws_a.id,
            owner_id=None,
            name="Alpha Secret Sales",
            df=df,
        )
        pipe_a = etl_svc.create_pipeline(
            session,
            tenant_id=t_a.id,
            workspace_id=ws_a.id,
            name="Alpha ETL",
            target_table="dw_fact_sales",
        )
        dash_a = dash_svc.create_dashboard(
            session,
            tenant_id=t_a.id,
            workspace_id=ws_a.id,
            name="Alpha Executive",
        )

        assert ds_svc.list_datasets(session, t_b.id) == []
        assert etl_svc.list_pipelines(session, t_b.id) == []
        assert dash_svc.list_dashboards(session, t_b.id) == []
        assert user_svc.list_users(session, t_b.id) == []

        with pytest.raises(NotFoundError):
            ds_svc.get_dataset(session, t_b.id, ds_a.id)
        with pytest.raises(NotFoundError):
            etl_svc.get_pipeline(session, t_b.id, pipe_a.id)
        with pytest.raises(NotFoundError):
            dash_svc.get_dashboard(session, t_b.id, dash_a.id)
