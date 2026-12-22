"""Local time-series forecasting for Revenue, Sales, and Inventory demand using Scikit-learn."""

from typing import Any

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge

from datasphere.core.exceptions import ValidationError


class ForecastingService:
    """Produces multi-horizon forecasts with prediction intervals using local Scikit-learn models."""

    @staticmethod
    def forecast_series(
        periods: list[str],
        values: list[float],
        horizon: int = 6,
    ) -> dict[str, Any]:
        """Forecast future periods using trend + seasonal index features with Ridge regression."""
        if len(values) < 4:
            raise ValidationError("At least 4 historical periods are required for forecasting.")
        if len(periods) != len(values):
            raise ValidationError("Periods and values must have equal length.")

        y = np.asarray(values, dtype=float)
        n = len(y)
        t = np.arange(n, dtype=float)
        x = np.column_stack(
            [
                t,
                np.sin(2 * np.pi * t / 12.0),
                np.cos(2 * np.pi * t / 12.0),
            ]
        )

        model = Ridge(alpha=1.0)
        model.fit(x, y)
        fitted = model.predict(x)
        residuals = y - fitted
        rmse = float(np.sqrt(np.mean(residuals**2)))

        future_t = np.arange(n, n + horizon, dtype=float)
        future_x = np.column_stack(
            [
                future_t,
                np.sin(2 * np.pi * future_t / 12.0),
                np.cos(2 * np.pi * future_t / 12.0),
            ]
        )
        preds = np.maximum(0.0, model.predict(future_x))

        forecast_items = []
        for step in range(horizon):
            margin = 1.96 * rmse * (1.0 + 0.08 * step)
            val = float(preds[step])
            forecast_items.append(
                {
                    "step": step + 1,
                    "label": f"T+{step + 1}",
                    "predicted_value": round(val, 2),
                    "lower_bound": round(max(0.0, val - margin), 2),
                    "upper_bound": round(val + margin, 2),
                }
            )

        return {
            "model": "RidgeSeasonalTrend",
            "historical_points": n,
            "rmse": round(rmse, 2),
            "historical": [
                {"label": p, "actual": round(float(v), 2), "fitted": round(float(f), 2)}
                for p, v, f in zip(periods, y, fitted, strict=True)
            ],
            "forecast": forecast_items,
        }

    @classmethod
    def forecast_revenue_from_sales(
        cls, df: pd.DataFrame, horizon: int = 6
    ) -> dict[str, Any]:
        """Aggregate monthly revenue from a sales DataFrame and forecast next `horizon` months."""
        if df.empty or "order_date" not in df.columns or "revenue" not in df.columns:
            raise ValidationError("Sales DataFrame must include 'order_date' and 'revenue'.")
        working = df[["order_date", "revenue"]].copy()
        working["order_date"] = pd.to_datetime(working["order_date"])
        monthly = (
            working.set_index("order_date")["revenue"]
            .resample("ME")
            .sum()
            .reset_index()
        )
        periods = monthly["order_date"].dt.strftime("%Y-%m").tolist()
        values = monthly["revenue"].astype(float).tolist()
        return cls.forecast_series(periods, values, horizon=horizon)

    @staticmethod
    def forecast_inventory_reorder(df: pd.DataFrame, forecast_days: int = 30) -> list[dict[str, Any]]:
        """Project SKU stock levels over `forecast_days` and flag reorder urgency."""
        if df.empty:
            return []
        results = []
        for row in df.to_dict(orient="records"):
            stock = float(row.get("stock_on_hand", 0))
            demand = float(row.get("avg_daily_demand", 1.0))
            lead = float(row.get("lead_time_days", 7))
            projected_stock = round(stock - demand * forecast_days, 1)
            days_until_stockout = round(stock / demand, 1) if demand > 0 else 999.0
            results.append(
                {
                    "sku": row.get("sku"),
                    "warehouse": row.get("warehouse"),
                    "current_stock": int(stock),
                    "projected_stock_after_horizon": projected_stock,
                    "days_until_stockout": days_until_stockout,
                    "reorder_recommended": days_until_stockout <= (lead + 7),
                }
            )
        return sorted(results, key=lambda r: r["days_until_stockout"])
