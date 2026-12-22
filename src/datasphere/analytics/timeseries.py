"""Time-series analysis, trend detection, comparative analytics, and anomaly detection."""

from typing import Any

import numpy as np
import pandas as pd

from datasphere.core.exceptions import ValidationError


class TimeSeriesAnalyzer:
    """Analyzes temporal business metrics, trends, MoM/YoY deltas, and anomalies."""

    @staticmethod
    def aggregate_period(
        df: pd.DataFrame,
        *,
        date_col: str,
        value_col: str,
        freq: str = "ME",
        agg: str = "sum",
    ) -> pd.DataFrame:
        """Resample a time-indexed series into monthly ('ME'), weekly ('W'), or daily ('D') buckets."""
        if date_col not in df.columns or value_col not in df.columns:
            raise ValidationError(f"Columns '{date_col}' and '{value_col}' must exist.")
        working = df[[date_col, value_col]].copy()
        working[date_col] = pd.to_datetime(working[date_col])
        working = working.sort_values(date_col)
        resampled = (
            working.set_index(date_col)[value_col]
            .resample(freq)
            .agg(agg)
            .reset_index()
        )
        resampled.columns = ["period", "value"]
        resampled["period_label"] = resampled["period"].dt.strftime("%Y-%m-%d")
        return resampled

    @staticmethod
    def trend_and_moving_average(
        values: list[float] | pd.Series, window: int = 3
    ) -> dict[str, Any]:
        """Compute moving average, linear trend slope, and overall direction."""
        series = pd.Series(values, dtype=float).dropna()
        if len(series) < 2:
            return {"slope": 0.0, "direction": "flat", "moving_average": series.tolist()}

        ma = series.rolling(window=min(window, len(series)), min_periods=1).mean().round(2)
        x = np.arange(len(series), dtype=float)
        slope = float(np.polyfit(x, series.to_numpy(), 1)[0])
        direction = "upward" if slope > 1e-6 else ("downward" if slope < -1e-6 else "flat")
        return {
            "slope": round(slope, 4),
            "direction": direction,
            "moving_average": ma.tolist(),
        }

    @staticmethod
    def detect_anomalies_zscore(
        values: list[float] | pd.Series, z_threshold: float = 2.5
    ) -> list[dict[str, Any]]:
        """Identify anomalous points whose absolute Z-score exceeds `z_threshold`."""
        series = pd.Series(values, dtype=float)
        mean_v = float(series.mean())
        std_v = float(series.std(ddof=0))
        if std_v == 0:
            return []

        anomalies: list[dict[str, Any]] = []
        for idx, val in enumerate(series):
            if pd.isna(val):
                continue
            z = (float(val) - mean_v) / std_v
            if abs(z) >= z_threshold:
                anomalies.append(
                    {
                        "index": idx,
                        "value": round(float(val), 4),
                        "z_score": round(z, 4),
                        "direction": "spike" if z > 0 else "drop",
                    }
                )
        return anomalies

    @staticmethod
    def period_over_period(current_value: float, previous_value: float) -> dict[str, float]:
        """Compute absolute and percentage change between two periods."""
        delta = current_value - previous_value
        pct = (delta / abs(previous_value)) * 100.0 if previous_value != 0 else 0.0
        return {
            "current": round(current_value, 2),
            "previous": round(previous_value, 2),
            "delta": round(delta, 2),
            "pct_change": round(pct, 2),
        }
