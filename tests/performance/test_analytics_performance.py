"""Performance benchmarks ensuring large datasets process within enterprise latency targets."""

import time

from datasphere.analytics.statistics import StatisticalAnalyzer
from datasphere.datasets.sample_generator import SampleDatasetGenerator
from datasphere.processing.cleaning import DataCleaner
from datasphere.quality.profiler import DataQualityMonitor


def test_10k_row_processing_and_analytics_latency() -> None:
    """Cleaning, profiling, and statistical analysis on 10,000 rows must complete under 5 seconds."""
    t0 = time.perf_counter()
    df = SampleDatasetGenerator.generate_sales_dataset(rows=10000, seed=42)
    cleaned, report = DataCleaner.clean_standard(df)
    profile = DataQualityMonitor.profile_dataframe(cleaned)
    stats = StatisticalAnalyzer.descriptive_statistics(cleaned, ["revenue", "profit", "quantity"])
    elapsed = time.perf_counter() - t0

    assert report.final_rows == 10000
    assert profile["overall_score"] == 100.0
    assert stats["revenue"]["count"] == 10000.0
    assert elapsed < 5.0
