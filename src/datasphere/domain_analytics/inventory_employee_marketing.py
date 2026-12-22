"""Inventory, Employee, and Marketing Analytics engines."""

from typing import Any

import pandas as pd


class InventoryAnalyticsService:
    """Computes inventory valuation, days-of-supply, and stockout risk alerts."""

    @staticmethod
    def analyze(df: pd.DataFrame) -> dict[str, Any]:
        """Analyze inventory levels and flag low-stock / stockout SKUs."""
        if df.empty:
            return {"total_skus": 0, "total_value": 0.0, "low_stock_skus": []}

        working = df.copy()
        working["days_of_supply"] = (
            working["stock_on_hand"] / working["avg_daily_demand"].replace(0, 0.1)
        ).round(1)
        low_stock = working[working["stock_on_hand"] <= working["reorder_point"]]
        by_warehouse = (
            working.groupby("warehouse", as_index=False)
            .agg(skus=("sku", "count"), total_units=("stock_on_hand", "sum"), total_value=("inventory_value", "sum"))
            .round(2)
            .to_dict(orient="records")
        )
        return {
            "total_skus": int(len(working)),
            "total_units": int(working["stock_on_hand"].sum()),
            "total_value": round(float(working["inventory_value"].sum()), 2),
            "low_stock_count": int(len(low_stock)),
            "low_stock_skus": low_stock[["sku", "warehouse", "stock_on_hand", "reorder_point", "days_of_supply"]]
            .head(20)
            .to_dict(orient="records"),
            "by_warehouse": by_warehouse,
        }


class EmployeeAnalyticsService:
    """Computes workforce headcount, compensation, performance, and attrition metrics."""

    @staticmethod
    def analyze(df: pd.DataFrame) -> dict[str, Any]:
        """Analyze workforce distribution and attrition rates by department."""
        if df.empty:
            return {"headcount": 0, "attrition_rate_pct": 0.0, "by_department": []}

        by_dept = (
            df.groupby("department", as_index=False)
            .agg(
                headcount=("employee_id", "count"),
                avg_salary=("annual_salary", "mean"),
                avg_performance=("performance_score", "mean"),
                attrition_rate=("attrition", "mean"),
            )
            .round(2)
            .to_dict(orient="records")
        )
        for row in by_dept:
            row["attrition_rate_pct"] = round(float(row.pop("attrition_rate")) * 100.0, 2)

        return {
            "headcount": int(len(df)),
            "avg_salary": round(float(df["annual_salary"].mean()), 2),
            "avg_performance": round(float(df["performance_score"].mean()), 2),
            "attrition_rate_pct": round(float(df["attrition"].mean()) * 100.0, 2),
            "by_department": by_dept,
        }


class MarketingAnalyticsService:
    """Computes campaign ROI, ROAS, CTR, conversion rate, and CAC."""

    @staticmethod
    def analyze(df: pd.DataFrame) -> dict[str, Any]:
        """Analyze marketing channel efficiency and return on ad spend."""
        if df.empty:
            return {"total_spend": 0.0, "roas": 0.0, "by_channel": []}

        total_spend = float(df["spend"].sum())
        total_rev = float(df["attributed_revenue"].sum())
        total_clicks = int(df["clicks"].sum())
        total_impressions = int(df["impressions"].sum())
        total_conv = int(df["conversions"].sum())

        by_channel = (
            df.groupby("channel", as_index=False)
            .agg(
                spend=("spend", "sum"),
                clicks=("clicks", "sum"),
                conversions=("conversions", "sum"),
                attributed_revenue=("attributed_revenue", "sum"),
            )
            .round(2)
        )
        by_channel["roas"] = (by_channel["attributed_revenue"] / by_channel["spend"].replace(0, 1)).round(2)
        by_channel["cac"] = (by_channel["spend"] / by_channel["conversions"].replace(0, 1)).round(2)

        return {
            "total_spend": round(total_spend, 2),
            "total_attributed_revenue": round(total_rev, 2),
            "roas": round(total_rev / total_spend, 2) if total_spend else 0.0,
            "ctr_pct": round((total_clicks / total_impressions) * 100.0, 2) if total_impressions else 0.0,
            "conversion_rate_pct": round((total_conv / total_clicks) * 100.0, 2) if total_clicks else 0.0,
            "cac": round(total_spend / total_conv, 2) if total_conv else 0.0,
            "by_channel": by_channel.to_dict(orient="records"),
        }
