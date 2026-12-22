"""KPI evaluation, Profit & Loss analysis, and Business Performance Scoring."""

from typing import Any

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from datasphere.database.models import KpiDefinition


class KpiAndPnlEngine:
    """Evaluates enterprise KPIs, P&L statements, and composite business health scores."""

    @staticmethod
    def evaluate_kpi_status(kpi: KpiDefinition) -> dict[str, Any]:
        """Evaluate whether a KPI is on_track, warning, or critical."""
        val = kpi.current_value
        if kpi.direction == "lower_better":
            if val <= kpi.target_value:
                status = "on_track"
            elif val <= kpi.warning_threshold:
                status = "warning"
            else:
                status = "critical"
            attainment = (kpi.target_value / val * 100.0) if val > 0 else 100.0
        else:
            if val >= kpi.target_value:
                status = "on_track"
            elif val >= kpi.warning_threshold:
                status = "warning"
            else:
                status = "critical"
            attainment = (val / kpi.target_value * 100.0) if kpi.target_value > 0 else 0.0

        return {
            "id": kpi.id,
            "name": kpi.name,
            "metric_key": kpi.metric_key,
            "category": kpi.category,
            "unit": kpi.unit,
            "current_value": round(val, 2),
            "target_value": round(kpi.target_value, 2),
            "attainment_pct": round(min(attainment, 200.0), 2),
            "status": status,
        }

    @classmethod
    def list_evaluated_kpis(cls, session: Session, tenant_id: str) -> list[dict[str, Any]]:
        """Load and evaluate all KPI definitions for a tenant."""
        kpis = session.scalars(
            select(KpiDefinition).where(KpiDefinition.tenant_id == tenant_id)
        ).all()
        return [cls.evaluate_kpi_status(k) for k in kpis]

    @staticmethod
    def compute_pnl_statement(
        df: pd.DataFrame,
        *,
        revenue_col: str = "revenue",
        cost_col: str = "cost",
        discount_col: str = "discount_amount",
        operating_expense_rate: float = 0.18,
        tax_rate: float = 0.21,
    ) -> dict[str, float]:
        """Compute structured Profit & Loss statement from sales/financial records."""
        if df.empty:
            return {
                "gross_revenue": 0.0,
                "discounts": 0.0,
                "net_revenue": 0.0,
                "cogs": 0.0,
                "gross_profit": 0.0,
                "gross_margin_pct": 0.0,
                "operating_expenses": 0.0,
                "ebitda": 0.0,
                "taxes": 0.0,
                "net_income": 0.0,
                "net_margin_pct": 0.0,
            }

        net_revenue = float(df[revenue_col].sum()) if revenue_col in df.columns else 0.0
        discounts = float(df[discount_col].sum()) if discount_col in df.columns else 0.0
        gross_revenue = net_revenue + discounts
        cogs = float(df[cost_col].sum()) if cost_col in df.columns else 0.0
        gross_profit = net_revenue - cogs
        opex = net_revenue * operating_expense_rate
        ebitda = gross_profit - opex
        taxes = max(0.0, ebitda * tax_rate)
        net_income = ebitda - taxes

        return {
            "gross_revenue": round(gross_revenue, 2),
            "discounts": round(discounts, 2),
            "net_revenue": round(net_revenue, 2),
            "cogs": round(cogs, 2),
            "gross_profit": round(gross_profit, 2),
            "gross_margin_pct": round((gross_profit / net_revenue) * 100.0, 2) if net_revenue else 0.0,
            "operating_expenses": round(opex, 2),
            "ebitda": round(ebitda, 2),
            "taxes": round(taxes, 2),
            "net_income": round(net_income, 2),
            "net_margin_pct": round((net_income / net_revenue) * 100.0, 2) if net_revenue else 0.0,
        }

    @staticmethod
    def business_performance_score(
        *,
        profit_margin_pct: float,
        revenue_growth_pct: float,
        customer_retention_pct: float,
        data_quality_score: float,
    ) -> dict[str, Any]:
        """Compute weighted 0-100 Enterprise Business Performance Score."""
        margin_score = min(100.0, max(0.0, profit_margin_pct * 1.4))
        growth_score = min(100.0, max(0.0, 50.0 + revenue_growth_pct * 2.0))
        retention_score = min(100.0, max(0.0, customer_retention_pct))
        quality_score = min(100.0, max(0.0, data_quality_score))

        composite = round(
            margin_score * 0.30
            + growth_score * 0.25
            + retention_score * 0.25
            + quality_score * 0.20,
            2,
        )
        grade = "A" if composite >= 85 else ("B" if composite >= 70 else ("C" if composite >= 55 else "D"))
        return {
            "composite_score": composite,
            "grade": grade,
            "components": {
                "profitability": round(margin_score, 2),
                "growth": round(growth_score, 2),
                "retention": round(retention_score, 2),
                "data_quality": round(quality_score, 2),
            },
        }
