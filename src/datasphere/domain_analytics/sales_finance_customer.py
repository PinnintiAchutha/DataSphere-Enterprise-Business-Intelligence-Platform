"""Sales, Financial, and Customer Analytics engines."""

from typing import Any

import pandas as pd

from datasphere.analytics.kpi_pnl import KpiAndPnlEngine
from datasphere.analytics.timeseries import TimeSeriesAnalyzer


class SalesAnalyticsService:
    """Computes sales performance by product, region, channel, and time."""

    @staticmethod
    def analyze(df: pd.DataFrame) -> dict[str, Any]:
        """Generate comprehensive sales breakdown from transaction DataFrame."""
        if df.empty:
            return {"summary": {}, "by_region": [], "by_product": [], "monthly_trend": []}

        by_region = (
            df.groupby("region", as_index=False)
            .agg(orders=("order_id", "count"), revenue=("revenue", "sum"), profit=("profit", "sum"))
            .sort_values("revenue", ascending=False)
            .round(2)
            .to_dict(orient="records")
        )
        by_product = (
            df.groupby("product_name", as_index=False)
            .agg(units=("quantity", "sum"), revenue=("revenue", "sum"), profit=("profit", "sum"))
            .sort_values("revenue", ascending=False)
            .round(2)
            .to_dict(orient="records")
        )
        monthly = TimeSeriesAnalyzer.aggregate_period(
            df, date_col="order_date", value_col="revenue", freq="ME"
        )
        return {
            "summary": {
                "total_revenue": round(float(df["revenue"].sum()), 2),
                "total_profit": round(float(df["profit"].sum()), 2),
                "total_orders": int(len(df)),
                "avg_order_value": round(float(df["revenue"].mean()), 2),
            },
            "by_region": by_region,
            "by_product": by_product,
            "monthly_trend": [
                {"period": r["period_label"], "revenue": round(float(r["value"]), 2)}
                for r in monthly.to_dict(orient="records")
            ],
        }


class FinancialAnalyticsService:
    """Computes P&L, margin structure, and regional profitability."""

    @staticmethod
    def analyze(df: pd.DataFrame) -> dict[str, Any]:
        """Compute financial health metrics and P&L statement."""
        discount_col = "discount_amount" if "discount_amount" in df.columns else "discount"
        pnl = KpiAndPnlEngine.compute_pnl_statement(df, discount_col=discount_col)
        by_category = (
            df.groupby("category", as_index=False)
            .agg(revenue=("revenue", "sum"), cost=("cost", "sum"), profit=("profit", "sum"))
            .round(2)
            .to_dict(orient="records")
            if not df.empty and "category" in df.columns
            else []
        )
        return {"pnl": pnl, "by_category": by_category}


class CustomerAnalyticsService:
    """Customer segmentation, retention analysis, and LTV profiling."""

    @staticmethod
    def analyze_retention_and_segments(df: pd.DataFrame) -> dict[str, Any]:
        """Analyze customer churn rate, retention rate, and segment LTV."""
        if df.empty:
            return {"retention_rate_pct": 0.0, "churn_rate_pct": 0.0, "segments": []}

        churn_rate = float(df["churned"].mean()) * 100.0 if "churned" in df.columns else 0.0
        retention_rate = 100.0 - churn_rate

        segments = (
            df.groupby("segment", as_index=False)
            .agg(
                customers=("customer_id", "count"),
                avg_monthly_spend=("monthly_spend", "mean"),
                avg_ltv=("lifetime_value", "mean"),
                churn_rate=("churned", "mean"),
            )
            .round(2)
            .to_dict(orient="records")
        )
        for seg in segments:
            seg["churn_rate_pct"] = round(float(seg.pop("churn_rate")) * 100.0, 2)

        return {
            "total_customers": int(len(df)),
            "retention_rate_pct": round(retention_rate, 2),
            "churn_rate_pct": round(churn_rate, 2),
            "avg_ltv": round(float(df["lifetime_value"].mean()), 2),
            "segments": segments,
        }
