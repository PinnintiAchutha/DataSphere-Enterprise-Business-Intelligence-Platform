"""Edge-case tests for StatisticalAnalyzer, TimeSeriesAnalyzer, FinancialMath, and AdvancedStats."""

import pandas as pd
import pytest

from datasphere.analytics.advanced_stats import AdvancedStatsEngine
from datasphere.analytics.financial_math import FinancialMathEngine
from datasphere.analytics.statistics import StatisticalAnalyzer
from datasphere.analytics.timeseries import TimeSeriesAnalyzer
from datasphere.core.exceptions import ValidationError


def test_statistics_and_timeseries_edge_cases() -> None:
    """Analytics engines should raise clean ValidationErrors on insufficient or invalid inputs."""
    small_df = pd.DataFrame({"a": [1.0, 2.0]})
    with pytest.raises(ValidationError):
        StatisticalAnalyzer.correlation_matrix(small_df)
    with pytest.raises(ValidationError):
        StatisticalAnalyzer.correlation_matrix(pd.DataFrame({"a": [1, 2], "b": [3, 4]}), method="bad")
    with pytest.raises(ValidationError):
        StatisticalAnalyzer.linear_regression(small_df, ["a"], "missing")

    flat = TimeSeriesAnalyzer.trend_and_moving_average([10.0], window=2)
    assert flat["direction"] == "flat"
    assert TimeSeriesAnalyzer.detect_anomalies_zscore([5.0, 5.0, 5.0]) == []


def test_financial_and_advanced_stats_edge_cases() -> None:
    """FinancialMath and AdvancedStats should validate inputs and handle boundary conditions."""
    with pytest.raises(ValidationError):
        FinancialMathEngine.net_present_value(-1.5, [100])
    with pytest.raises(ValidationError):
        FinancialMathEngine.internal_rate_of_return([100, 200, 300])
    with pytest.raises(ValidationError):
        FinancialMathEngine.break_even_analysis(1000, 10, 15)
    with pytest.raises(ValidationError):
        AdvancedStatsEngine.holt_exponential_smoothing([1.0, 2.0])
