"""Idempotent local database seed script generating realistic enterprise BI data."""

from datetime import UTC, datetime, timedelta
import random

from sqlalchemy import select
from sqlalchemy.orm import Session

from datasphere.core.constants import UserRole
from datasphere.database.models import (
    Dashboard,
    DashboardWidget,
    KpiDefinition,
    Tenant,
    User,
    WarehouseFactSales,
    Workspace,
)
from datasphere.security.hashing import PasswordHasher


def seed_database(session: Session) -> dict[str, str]:
    """Populate default tenant, workspace, users, KPIs, and 360+ warehouse sales facts."""
    existing_tenant = session.scalar(select(Tenant).where(Tenant.slug == "datasphere-corp"))
    if existing_tenant is not None:
        return {"tenant_id": existing_tenant.id, "status": "already_seeded"}

    tenant = Tenant(
        name="DataSphere Global Corp",
        slug="datasphere-corp",
        industry="Enterprise SaaS & Retail",
        plan_tier="enterprise",
    )
    session.add(tenant)
    session.flush()

    workspace = Workspace(
        tenant_id=tenant.id,
        name="Executive Analytics",
        slug="executive-analytics",
        description="Primary enterprise BI workspace",
        is_default=True,
    )
    session.add(workspace)
    session.flush()

    hasher = PasswordHasher(rounds=4)
    users = [
        User(
            tenant_id=tenant.id,
            email="admin@datasphere.local",
            username="admin",
            full_name="Elena Vance",
            hashed_password=hasher.hash_password("Admin@12345"),
            role=UserRole.ORG_ADMIN.value,
            department="IT & Governance",
        ),
        User(
            tenant_id=tenant.id,
            email="analyst@datasphere.local",
            username="analyst",
            full_name="Marcus Chen",
            hashed_password=hasher.hash_password("Analyst@12345"),
            role=UserRole.BI_ANALYST.value,
            department="Business Intelligence",
        ),
        User(
            tenant_id=tenant.id,
            email="exec@datasphere.local",
            username="executive",
            full_name="Sophia Patel",
            hashed_password=hasher.hash_password("Exec@12345"),
            role=UserRole.EXECUTIVE.value,
            department="Executive Leadership",
        ),
    ]
    session.add_all(users)
    session.flush()

    rng = random.Random(42)
    products = [
        ("PROD-101", "DataSphere Cloud Suite", "Software", 1200.0, 320.0),
        ("PROD-102", "Enterprise ETL Connector", "Infrastructure", 850.0, 210.0),
        ("PROD-103", "Predictive Analytics Pack", "AI & ML", 1500.0, 410.0),
        ("PROD-104", "Governance & Audit Shield", "Security", 950.0, 240.0),
        ("PROD-105", "Executive BI Seat", "Software", 450.0, 95.0),
    ]
    regions = ["North America", "Europe", "Asia Pacific", "Latin America"]
    segments = ["Enterprise", "Mid-Market", "SMB"]
    channels = ["Direct", "Partner", "Self-Serve"]

    base_date = datetime(2026, 1, 1, tzinfo=UTC)
    facts: list[WarehouseFactSales] = []
    total_rev = 0.0
    total_profit = 0.0
    for idx in range(360):
        prod_id, prod_name, category, price, unit_cost = products[idx % len(products)]
        qty = rng.randint(1, 12)
        discount = round(price * qty * rng.choice([0.0, 0.05, 0.1]), 2)
        revenue = round(price * qty - discount, 2)
        cost = round(unit_cost * qty, 2)
        profit = round(revenue - cost, 2)
        total_rev += revenue
        total_profit += profit
        facts.append(
            WarehouseFactSales(
                tenant_id=tenant.id,
                order_id=f"ORD-{10000 + idx}",
                order_date=base_date + timedelta(days=idx % 350),
                customer_id=f"CUST-{(idx % 75) + 1:03d}",
                customer_segment=segments[idx % len(segments)],
                product_id=prod_id,
                product_name=prod_name,
                category=category,
                region=regions[idx % len(regions)],
                channel=channels[idx % len(channels)],
                quantity=qty,
                unit_price=price,
                discount_amount=discount,
                revenue=revenue,
                cost=cost,
                profit=profit,
            )
        )
    session.add_all(facts)

    kpis = [
        KpiDefinition(
            tenant_id=tenant.id,
            name="Total Annual Revenue",
            metric_key="total_revenue",
            category="Financial",
            unit="USD",
            target_value=2500000.0,
            warning_threshold=2000000.0,
            critical_threshold=1500000.0,
            current_value=round(total_rev, 2),
        ),
        KpiDefinition(
            tenant_id=tenant.id,
            name="Net Profit Margin",
            metric_key="profit_margin_pct",
            category="Financial",
            unit="%",
            target_value=68.0,
            warning_threshold=55.0,
            critical_threshold=45.0,
            current_value=round((total_profit / total_rev) * 100, 2) if total_rev else 0.0,
        ),
    ]
    session.add_all(kpis)

    dashboard = Dashboard(
        tenant_id=tenant.id,
        workspace_id=workspace.id,
        owner_id=users[0].id,
        name="Executive Overview",
        description="Default enterprise revenue, profit, and regional performance dashboard",
        is_default=True,
        is_public=True,
    )
    session.add(dashboard)
    session.flush()

    session.add_all(
        [
            DashboardWidget(
                tenant_id=tenant.id,
                dashboard_id=dashboard.id,
                title="Monthly Revenue Trend",
                widget_type="chart",
                chart_type="line",
                width=8,
                height=4,
            ),
            DashboardWidget(
                tenant_id=tenant.id,
                dashboard_id=dashboard.id,
                title="Revenue by Region",
                widget_type="chart",
                chart_type="bar",
                position_x=8,
                width=4,
                height=4,
            ),
        ]
    )
    session.flush()
    return {"tenant_id": tenant.id, "workspace_id": workspace.id, "status": "seeded"}
