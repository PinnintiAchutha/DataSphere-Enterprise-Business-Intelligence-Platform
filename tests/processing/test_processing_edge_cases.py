"""Edge-case tests for DataCleaner and DataTransformer."""

import numpy as np
import pandas as pd
import pytest

from datasphere.core.exceptions import DataProcessingError
from datasphere.processing.cleaning import DataCleaner
from datasphere.processing.transforms import DataTransformer


def test_cleaner_handles_empty_and_all_null_columns() -> None:
    """DataCleaner should handle empty DataFrames and all-null columns gracefully."""
    empty_df = pd.DataFrame({"a": pd.Series(dtype=float), "b": pd.Series(dtype=str)})
    cleaned, report = DataCleaner.clean_standard(empty_df)
    assert cleaned.empty
    assert report.initial_rows == 0

    null_df = pd.DataFrame({"num": [np.nan, np.nan], "cat": [None, None]})
    imputed, filled = DataCleaner.impute_missing(null_df, strategy="mode")
    assert filled == 4
    assert imputed["cat"].iloc[0] == "Unknown"


def test_transformer_error_branches_and_scaling() -> None:
    """DataTransformer should raise DataProcessingError on invalid columns/ops and scale constant cols."""
    df = pd.DataFrame({"x": [5.0, 5.0, 5.0], "y": [10.0, 20.0, 30.0]})
    norm = DataTransformer.normalize_minmax(df, ["x", "y"])
    assert (norm["x"] == 0.0).all()
    assert norm["y"].iloc[2] == 1.0

    std = DataTransformer.standardize_zscore(df, ["x", "y"])
    assert (std["x"] == 0.0).all()

    with pytest.raises(DataProcessingError):
        DataTransformer.filter_rows(df, "missing_col", "eq", 1)
    with pytest.raises(DataProcessingError):
        DataTransformer.filter_rows(df, "x", "invalid_op", 1)
    with pytest.raises(DataProcessingError):
        DataTransformer.apply_steps(df, [{"op": "unknown_step"}])
