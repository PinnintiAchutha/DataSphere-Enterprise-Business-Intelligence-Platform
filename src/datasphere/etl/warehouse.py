"""Simulated Enterprise Data Warehouse and OLAP Cube query service."""

from typing import Any

import pandas as pd
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from datasphere.database.models import WarehouseFactSales


class WarehouseService:
    """Queries star-schema warehouse facts for enterprise dashboards and OLAP slicing."""

    @staticmethod
    def load_sales_dataframe(session: Session, tenant_id: str) -> pd.DataFrame:
        """Load tenant's dw_fact_sales rows into a DataFrame for OLAP & analytics."""
        rows = session.scalars(
            select(WarehouseFactSales)
            .where(WarehouseFactSales.tenant_id == tenant_id)
            .order_by(WarehouseFactSales.order_date)
        ).all()
        if not rows:
            return pd.DataFrame()
        return pd.DataFrame(
            [
                {
                    "order_id": r.order_id,
                    "order_date": r.order_date,
                    "customer_id": r.customer_id,
                    "customer_segment": r.customer_segment,
                    "product_id": r.product_id,
                    "product_name": r.product_name,
                    "category": r.category,
                    "region": r.region,
                    "channel": r.channel,
                    "quantity": r.quantity,
                    "unit_price": r.unit_price,
                    "discount_amount": r.discount_amount,
                    "revenue": r.revenue,
                    "cost": r.cost,
                    "profit": r.profit,
                }
                for r in rows
            ]
        )

    @staticmethod
    def get_executive_summary(session: Session, tenant_id: str) -> dict[str, Any]:
        """Compute core executive KPIs directly from warehouse database records."""
        row = session.execute(
            select(
                func.count(WarehouseFactSales.id),
                func.coalesce(func.sum(WarehouseFactSales.revenue), 0.0),
                func.coalesce(func.sum(WarehouseFactSales.cost), 0.0),
                func.coalesce(func.sum(WarehouseFactSales.profit), 0.0),
                func.coalesce(func.sum(WarehouseFactSales.quantity), 0),
                func.count(func.distinct(WarehouseFactSales.customer_id)),
            ).where(WarehouseFactSales.tenant_id == tenant_id)
        ).one()
        total_orders = int(row[0] or 0)
        total_revenue = round(float(row[1] or 0.0), 2)
        total_cost = round(float(row[2] or 0.0), 2)
        net_profit = round(float(row[3] or 0.0), 2)
        total_units = int(row[4] or 0)
        total_customers = int(row[5] or 0)
        profit_margin = round((net_profit / total_revenue) * 100.0, 2) if total_revenue else 0.0
        avg_order_value = round(total_revenue / total_orders, 2) if total_orders else 0.0

        return {
            "total_orders": total_orders,
            "total_revenue": total_revenue,
            "total_cost": total_cost,
            "net_profit": net_profit,
            "profit_margin_pct": profit_margin,
            "total_units_sold": total_units,
            "total_customers": total_customers,
            "avg_order_value": avg_order_value,
        }

    @classmethod
    def olap_rollup(
        cls,
        session: Session,
        tenant_id: str,
        *,
        dimensions: list[str],
        filters: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """Perform OLAP slice-and-dice + rollup across star-schema dimensions."""
        df = cls.load_sales_dataframe(session, tenant_id)
        if df.empty:
            return []
        if filters:
            for col, val in filters.items():
                if col in df.columns and val is not None:
                    df = df[df[col] == val]
        if df.empty:
            return []

        valid_dims = [d for d in dimensions if d in df.columns]
        if not valid_dims:
            valid_dims = ["region"]

        grouped = (
            df.groupby(valid_dims, as_index=False)
            .agg(
                orders=("order_id", "count"),
                units=("quantity", "sum"),
                revenue=("revenue", "sum"),
                cost=("cost", "sum"),
                profit=("profit", "sum"),
            )
            .sort_values("revenue", ascending=False)
        )
        for num_col in ("revenue", "cost", "profit"):
            grouped[num_col] = grouped[num_col].round(2)
        return grouped.to_dict(orient="records")
