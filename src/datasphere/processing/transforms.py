"""Data transformation engine: filtering, sorting, aggregation, normalization, and computed columns."""

from typing import Any

import numpy as np
import pandas as pd

from datasphere.core.exceptions import DataProcessingError


class DataTransformer:
    """Applies declarative transformation steps to Pandas DataFrames."""

    @staticmethod
    def filter_rows(
        df: pd.DataFrame, column: str, operator: str, value: Any
    ) -> pd.DataFrame:
        """Filter DataFrame rows using safe comparison operators."""
        if column not in df.columns:
            raise DataProcessingError(f"Column '{column}' does not exist.")
        series = df[column]
        ops = {
            "eq": series == value,
            "ne": series != value,
            "gt": series > value,
            "gte": series >= value,
            "lt": series < value,
            "lte": series <= value,
            "contains": series.astype(str).str.contains(str(value), case=False, na=False),
            "in": series.isin(value if isinstance(value, list) else [value]),
        }
        mask = ops.get(operator)
        if mask is None:
            raise DataProcessingError(f"Unsupported filter operator '{operator}'.")
        return df[mask].reset_index(drop=True)

    @staticmethod
    def aggregate(
        df: pd.DataFrame,
        group_by: list[str],
        aggregations: dict[str, str],
    ) -> pd.DataFrame:
        """Group by dimensions and compute summary aggregations."""
        for col in group_by:
            if col not in df.columns:
                raise DataProcessingError(f"Group-by column '{col}' not found.")
        for col in aggregations:
            if col not in df.columns:
                raise DataProcessingError(f"Aggregation column '{col}' not found.")
        grouped = df.groupby(group_by, as_index=False).agg(aggregations)
        return grouped

    @staticmethod
    def normalize_minmax(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
        """Scale numeric columns to [0, 1] range."""
        result = df.copy()
        for col in columns:
            if col not in result.columns:
                raise DataProcessingError(f"Column '{col}' not found.")
            min_v = float(result[col].min())
            max_v = float(result[col].max())
            span = max_v - min_v
            result[col] = (result[col] - min_v) / span if span > 0 else 0.0
        return result

    @staticmethod
    def standardize_zscore(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
        """Standardize numeric columns to zero mean and unit variance."""
        result = df.copy()
        for col in columns:
            if col not in result.columns:
                raise DataProcessingError(f"Column '{col}' not found.")
            mean_v = float(result[col].mean())
            std_v = float(result[col].std(ddof=0))
            result[col] = (result[col] - mean_v) / std_v if std_v > 0 else 0.0
        return result

    @staticmethod
    def add_computed_ratio(
        df: pd.DataFrame,
        target_col: str,
        numerator_col: str,
        denominator_col: str,
        multiplier: float = 1.0,
    ) -> pd.DataFrame:
        """Add a safe ratio column avoiding division by zero."""
        result = df.copy()
        denom = result[denominator_col].replace(0, np.nan)
        result[target_col] = ((result[numerator_col] / denom) * multiplier).fillna(0.0)
        return result

    @classmethod
    def apply_steps(
        cls, df: pd.DataFrame, steps: list[dict[str, Any]]
    ) -> pd.DataFrame:
        """Execute an ordered list of declarative transformation steps."""
        current = df.copy()
        for step in steps:
            op = step.get("op")
            if op == "filter":
                current = cls.filter_rows(
                    current, step["column"], step["operator"], step["value"]
                )
            elif op == "sort":
                current = current.sort_values(
                    by=step["by"], ascending=step.get("ascending", True)
                ).reset_index(drop=True)
            elif op == "select":
                current = current[step["columns"]]
            elif op == "aggregate":
                current = cls.aggregate(current, step["group_by"], step["aggregations"])
            elif op == "normalize":
                current = cls.normalize_minmax(current, step["columns"])
            elif op == "standardize":
                current = cls.standardize_zscore(current, step["columns"])
            else:
                raise DataProcessingError(f"Unknown transformation step '{op}'.")
        return current
