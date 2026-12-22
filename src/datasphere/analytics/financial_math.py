"""Enterprise financial mathematics: NPV, IRR, DCF, Break-Even, Unit Economics, and Cohort Retention."""

from typing import Any

import numpy as np
import pandas as pd

from datasphere.core.exceptions import ValidationError


class FinancialMathEngine:
    """Pure-Python/NumPy financial modeling and SaaS/retail unit economics calculators."""

    @staticmethod
    def net_present_value(discount_rate: float, cash_flows: list[float]) -> float:
        """Calculate Net Present Value (NPV) for periodic cash flows starting at t=0."""
        if discount_rate <= -1.0:
            raise ValidationError("Discount rate must be greater than -1.0.")
        npv = sum(cf / ((1.0 + discount_rate) ** t) for t, cf in enumerate(cash_flows))
        return round(float(npv), 2)

    @staticmethod
    def internal_rate_of_return(cash_flows: list[float], max_iter: int = 200) -> float:
        """Compute Internal Rate of Return (IRR) via Newton-Raphson / bisection."""
        if not cash_flows or all(cf >= 0 for cf in cash_flows) or all(cf <= 0 for cf in cash_flows):
            raise ValidationError("Cash flows must contain both positive and negative values.")

        low, high = -0.99, 10.0
        for _ in range(max_iter):
            mid = (low + high) / 2.0
            npv = sum(cf / ((1.0 + mid) ** t) for t, cf in enumerate(cash_flows))
            if abs(npv) < 1e-6:
                return round(mid * 100.0, 2)
            if npv > 0:
                low = mid
            else:
                high = mid
        return round(((low + high) / 2.0) * 100.0, 2)

    @staticmethod
    def break_even_analysis(
        fixed_costs: float, unit_price: float, unit_variable_cost: float
    ) -> dict[str, float]:
        """Compute break-even units and break-even revenue."""
        contribution_margin = unit_price - unit_variable_cost
        if contribution_margin <= 0:
            raise ValidationError("Unit price must exceed unit variable cost.")
        be_units = fixed_costs / contribution_margin
        be_revenue = be_units * unit_price
        return {
            "contribution_margin_per_unit": round(contribution_margin, 2),
            "contribution_margin_ratio_pct": round((contribution_margin / unit_price) * 100.0, 2),
            "break_even_units": round(be_units, 2),
            "break_even_revenue": round(be_revenue, 2),
        }

    @staticmethod
    def saas_unit_economics(
        *,
        arpu_monthly: float,
        gross_margin_pct: float,
        monthly_churn_pct: float,
        cac: float,
        revenue_growth_pct: float,
        ebitda_margin_pct: float,
    ) -> dict[str, float | bool]:
        """Compute LTV, LTV:CAC ratio, CAC payback months, and Rule of 40."""
        churn_rate = max(0.001, monthly_churn_pct / 100.0)
        ltv = (arpu_monthly * (gross_margin_pct / 100.0)) / churn_rate
        ltv_cac = ltv / cac if cac > 0 else 0.0
        payback_months = cac / (arpu_monthly * (gross_margin_pct / 100.0)) if arpu_monthly > 0 else 0.0
        rule_of_40 = revenue_growth_pct + ebitda_margin_pct
        return {
            "ltv": round(ltv, 2),
            "ltv_cac_ratio": round(ltv_cac, 2),
            "cac_payback_months": round(payback_months, 1),
            "rule_of_40_score": round(rule_of_40, 2),
            "passes_rule_of_40": rule_of_40 >= 40.0,
        }

    @staticmethod
    def cohort_retention_matrix(
        df: pd.DataFrame,
        *,
        customer_col: str = "customer_id",
        date_col: str = "order_date",
    ) -> dict[str, Any]:
        """Build a monthly cohort retention percentage matrix from transaction records."""
        if df.empty:
            return {"cohorts": [], "matrix": []}
        working = df[[customer_col, date_col]].copy()
        working[date_col] = pd.to_datetime(working[date_col])
        working["order_month"] = working[date_col].dt.to_period("M")
        first_month = working.groupby(customer_col)["order_month"].transform("min")
        working["cohort_month"] = first_month
        working["cohort_index"] = (
            (working["order_month"].dt.year - working["cohort_month"].dt.year) * 12
            + (working["order_month"].dt.month - working["cohort_month"].dt.month)
        )
        cohort_counts = (
            working.groupby(["cohort_month", "cohort_index"])[customer_col]
            .nunique()
            .unstack(fill_value=0)
        )
        cohort_sizes = cohort_counts.iloc[:, 0].replace(0, np.nan)
        retention = (cohort_counts.divide(cohort_sizes, axis=0) * 100.0).fillna(0.0).round(1)
        retention.index = retention.index.astype(str)
        return {
            "cohorts": list(retention.index),
            "periods": [int(c) for c in retention.columns],
            "matrix": retention.to_dict(orient="index"),
        }
