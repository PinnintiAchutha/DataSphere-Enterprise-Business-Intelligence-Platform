"""Factory Boy factories for DataSphere ORM models."""

import factory

from datasphere.core.constants import DatasetFormat, UserRole
from datasphere.database.models import (
    Dashboard,
    Dataset,
    EtlPipeline,
    KpiDefinition,
    Tenant,
    User,
    Workspace,
)
from datasphere.security.hashing import PasswordHasher

_HASHER = PasswordHasher(rounds=4)


class TenantFactory(factory.Factory):
    """Factory for Tenant ORM instances."""

    class Meta:
        model = Tenant

    name = factory.Sequence(lambda n: f"Enterprise Org {n}")
    slug = factory.Sequence(lambda n: f"enterprise-org-{n}")
    industry = "Technology"
    plan_tier = "enterprise"
    max_users = 250
    max_datasets = 500


class WorkspaceFactory(factory.Factory):
    """Factory for Workspace ORM instances."""

    class Meta:
        model = Workspace

    name = factory.Sequence(lambda n: f"BI Workspace {n}")
    slug = factory.Sequence(lambda n: f"bi-workspace-{n}")
    description = "Automated test workspace"
    is_default = False


class UserFactory(factory.Factory):
    """Factory for User ORM instances."""

    class Meta:
        model = User

    email = factory.Sequence(lambda n: f"user{n}@datasphere.io")
    username = factory.Sequence(lambda n: f"user_{n}")
    full_name = factory.Faker("name")
    hashed_password = factory.LazyFunction(lambda: _HASHER.hash_password("TestPass123"))
    role = UserRole.BI_ANALYST.value
    department = "Analytics"
    is_active = True


class DatasetFactory(factory.Factory):
    """Factory for Dataset ORM instances."""

    class Meta:
        model = Dataset

    name = factory.Sequence(lambda n: f"Dataset {n}")
    description = "Generated test dataset"
    source_format = DatasetFormat.CSV.value
    file_path = factory.Sequence(lambda n: f"data/uploads/ds_{n}.csv")
    row_count = 100
    column_count = 5
    file_size_bytes = 2048


class PipelineFactory(factory.Factory):
    """Factory for EtlPipeline ORM instances."""

    class Meta:
        model = EtlPipeline

    name = factory.Sequence(lambda n: f"Pipeline {n}")
    target_table = "dw_fact_sales"
    description = "Automated ETL pipeline"


class KpiFactory(factory.Factory):
    """Factory for KpiDefinition ORM instances."""

    class Meta:
        model = KpiDefinition

    name = factory.Sequence(lambda n: f"KPI {n}")
    metric_key = factory.Sequence(lambda n: f"kpi_metric_{n}")
    category = "Financial"
    unit = "USD"
    target_value = 100000.0
    warning_threshold = 80000.0
    critical_threshold = 60000.0
    current_value = 95000.0


class DashboardFactory(factory.Factory):
    """Factory for Dashboard ORM instances."""

    class Meta:
        model = Dashboard

    name = factory.Sequence(lambda n: f"Dashboard {n}")
    description = "Custom executive dashboard"
    is_public = True
