"""Statistical analysis engine: descriptive stats, correlation, hypothesis tests, and regression."""

from typing import Any

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from datasphere.core.exceptions import ValidationError


class StatisticalAnalyzer:
    """Performs descriptive, inferential, correlation, and regression analytics locally."""

    @staticmethod
    def descriptive_statistics(
        df: pd.DataFrame, columns: list[str] | None = None
    ) -> dict[str, dict[str, float]]:
        """Compute count, mean, std, min, quartiles, max, skewness, and kurtosis."""
        num_df = df[columns] if columns else df.select_dtypes(include=[np.number])
        num_df = num_df.select_dtypes(include=[np.number])
        results: dict[str, dict[str, float]] = {}
        for col in num_df.columns:
            series = num_df[col].dropna()
            if series.empty:
                continue
            results[str(col)] = {
                "count": float(len(series)),
                "mean": round(float(series.mean()), 4),
                "median": round(float(series.median()), 4),
                "std": round(float(series.std(ddof=1)) if len(series) > 1 else 0.0, 4),
                "min": round(float(series.min()), 4),
                "q25": round(float(series.quantile(0.25)), 4),
                "q75": round(float(series.quantile(0.75)), 4),
                "max": round(float(series.max()), 4),
                "skewness": round(float(series.skew()) if len(series) > 2 else 0.0, 4),
                "kurtosis": round(float(series.kurt()) if len(series) > 3 else 0.0, 4),
            }
        return results

    @staticmethod
    def correlation_matrix(
        df: pd.DataFrame,
        method: str = "pearson",
        columns: list[str] | None = None,
    ) -> dict[str, dict[str, float]]:
        """Compute Pearson, Spearman, or Kendall correlation matrix."""
        if method not in ("pearson", "spearman", "kendall"):
            raise ValidationError(f"Unsupported correlation method '{method}'.")
        num_df = df[columns] if columns else df.select_dtypes(include=[np.number])
        num_df = num_df.select_dtypes(include=[np.number])
        if num_df.shape[1] < 2:
            raise ValidationError("At least two numeric columns are required for correlation.")
        corr = num_df.corr(method=method).fillna(0.0).round(4)  # type: ignore[arg-type]
        return {str(col): {str(idx): float(val) for idx, val in row.items()} for col, row in corr.items()}

    @staticmethod
    def two_sample_ttest(
        group_a: pd.Series, group_b: pd.Series, equal_var: bool = False
    ) -> dict[str, float | bool]:
        """Run Welch's or Student's two-sample t-test using SciPy."""
        a = group_a.dropna().to_numpy(dtype=float)
        b = group_b.dropna().to_numpy(dtype=float)
        if len(a) < 2 or len(b) < 2:
            raise ValidationError("Each group must have at least 2 observations for a t-test.")
        stat, p_val = stats.ttest_ind(a, b, equal_var=equal_var)
        return {
            "t_statistic": round(float(stat), 4),
            "p_value": round(float(p_val), 6),
            "significant_at_0_05": bool(p_val < 0.05),
        }

    @staticmethod
    def linear_regression(
        df: pd.DataFrame, feature_cols: list[str], target_col: str
    ) -> dict[str, Any]:
        """Fit an ordinary least-squares regression model using Scikit-learn."""
        needed = feature_cols + [target_col]
        missing = [c for c in needed if c not in df.columns]
        if missing:
            raise ValidationError(f"Missing columns for regression: {missing}")

        clean = df[needed].dropna()
        if len(clean) < 5:
            raise ValidationError("At least 5 complete rows are required for regression.")

        x = clean[feature_cols].to_numpy(dtype=float)
        y = clean[target_col].to_numpy(dtype=float)

        model = LinearRegression()
        model.fit(x, y)
        preds = model.predict(x)

        return {
            "target": target_col,
            "features": feature_cols,
            "intercept": round(float(model.intercept_), 4),
            "coefficients": {
                col: round(float(coef), 4)
                for col, coef in zip(feature_cols, model.coef_, strict=True)
            },
            "r2_score": round(float(r2_score(y, preds)), 4),
            "rmse": round(float(np.sqrt(mean_squared_error(y, preds))), 4),
            "mae": round(float(mean_absolute_error(y, preds)), 4),
            "n_samples": len(clean),
        }
