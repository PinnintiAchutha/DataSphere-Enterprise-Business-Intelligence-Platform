"""Advanced statistical testing, Holt-Winters smoothing, and PCA dimensionality reduction."""

from typing import Any

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

from datasphere.core.exceptions import ValidationError


class AdvancedStatsEngine:
    """Provides ANOVA, Chi-Square, Holt-Winters smoothing, and PCA."""

    @staticmethod
    def one_way_anova(df: pd.DataFrame, group_col: str, value_col: str) -> dict[str, Any]:
        """Run one-way ANOVA across groups using SciPy."""
        groups = [
            grp[value_col].dropna().to_numpy(dtype=float)
            for _, grp in df.groupby(group_col)
            if len(grp[value_col].dropna()) >= 2
        ]
        if len(groups) < 2:
            raise ValidationError("At least 2 groups with >=2 observations are required for ANOVA.")
        f_stat, p_val = stats.f_oneway(*groups)
        return {
            "f_statistic": round(float(f_stat), 4),
            "p_value": round(float(p_val), 6),
            "num_groups": len(groups),
            "significant_at_0_05": bool(p_val < 0.05),
        }

    @staticmethod
    def chi_square_independence(
        df: pd.DataFrame, col_a: str, col_b: str
    ) -> dict[str, Any]:
        """Run Pearson Chi-Square test of independence between two categorical columns."""
        contingency = pd.crosstab(df[col_a], df[col_b])
        if contingency.shape[0] < 2 or contingency.shape[1] < 2:
            raise ValidationError("Both categorical columns must have at least 2 distinct values.")
        chi2, p_val, dof, _ = stats.chi2_contingency(contingency)
        return {
            "chi2_statistic": round(float(chi2), 4),
            "p_value": round(float(p_val), 6),
            "degrees_of_freedom": int(dof),
            "significant_at_0_05": bool(p_val < 0.05),
        }

    @staticmethod
    def holt_exponential_smoothing(
        values: list[float],
        alpha: float = 0.4,
        beta: float = 0.2,
        horizon: int = 6,
    ) -> dict[str, Any]:
        """Double exponential smoothing (Holt's linear trend) implemented in pure NumPy."""
        if len(values) < 3:
            raise ValidationError("At least 3 data points are required for Holt smoothing.")
        level = float(values[0])
        trend = float(values[1] - values[0])
        fitted = [level]
        for val in values[1:]:
            prev_level = level
            level = alpha * float(val) + (1.0 - alpha) * (level + trend)
            trend = beta * (level - prev_level) + (1.0 - beta) * trend
            fitted.append(round(level, 2))
        forecast = [round(max(0.0, level + (h + 1) * trend), 2) for h in range(horizon)]
        return {"fitted": fitted, "forecast": forecast, "final_level": round(level, 2), "final_trend": round(trend, 4)}

    @staticmethod
    def principal_component_analysis(
        df: pd.DataFrame, feature_cols: list[str], n_components: int = 2
    ) -> dict[str, Any]:
        """Run standardized PCA using Scikit-learn."""
        clean = df[feature_cols].dropna()
        if len(clean) < max(5, n_components + 1):
            raise ValidationError("Insufficient rows for PCA.")
        x_scaled = StandardScaler().fit_transform(clean.to_numpy(dtype=float))
        pca = PCA(n_components=min(n_components, len(feature_cols)))
        transformed = pca.fit_transform(x_scaled)
        return {
            "explained_variance_ratio": [round(float(r), 4) for r in pca.explained_variance_ratio_],
            "cumulative_variance_pct": round(float(np.sum(pca.explained_variance_ratio_)) * 100.0, 2),
            "n_samples": len(clean),
            "components_preview": transformed[:10].round(4).tolist(),
        }
