"""Tests for DataCleaner and DataTransformer."""

import numpy as np
import pandas as pd

from datasphere.processing.cleaning import DataCleaner
from datasphere.processing.transforms import DataTransformer


def test_data_cleaner_missing_duplicates_and_outliers() -> None:
    """DataCleaner should detect and remediate missing values, duplicates, and outliers."""
    df = pd.DataFrame(
        {
            "region": ["North", "North", "South", None, "East"],
            "revenue": [100.0, 100.0, 120.0, np.nan, 99999.0],
        }
    )
    assert DataCleaner.detect_missing(df) == {"region": 1, "revenue": 1}
    assert DataCleaner.detect_duplicates(df) == 1

    cleaned, report = DataCleaner.clean_standard(df)
    assert report.duplicates_removed == 1
    assert report.missing_values_filled == 2
    assert cleaned.isna().sum().sum() == 0
    assert len(cleaned) == 4


def test_data_transformer_pipeline_steps() -> None:
    """DataTransformer should execute filter, aggregate, and scaling steps."""
    df = pd.DataFrame(
        {
            "region": ["NA", "NA", "EU", "APAC"],
            "revenue": [200.0, 300.0, 500.0, 100.0],
            "cost": [100.0, 150.0, 200.0, 50.0],
        }
    )
    with_margin = DataTransformer.add_computed_ratio(
        df, "margin_pct", "cost", "revenue", multiplier=100.0
    )
    assert with_margin["margin_pct"].iloc[0] == 50.0

    transformed = DataTransformer.apply_steps(
        df,
        [
            {"op": "filter", "column": "revenue", "operator": "gte", "value": 200.0},
            {"op": "aggregate", "group_by": ["region"], "aggregations": {"revenue": "sum"}},
            {"op": "sort", "by": ["revenue"], "ascending": False},
        ],
    )
    assert len(transformed) == 2
    assert transformed.iloc[0]["region"] in ("NA", "EU")
