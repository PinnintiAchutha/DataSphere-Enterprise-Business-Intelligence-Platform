"""Data cleaning engine: missing-value imputation, deduplication, normalization, and outlier capping."""

from dataclasses import dataclass
from typing import Literal

import numpy as np
import pandas as pd


@dataclass
class CleaningReport:
    """Summary of cleaning operations applied to a DataFrame."""

    initial_rows: int
    final_rows: int
    duplicates_removed: int
    missing_values_filled: int
    outliers_capped: int


class DataCleaner:
    """Stateless, deterministic data cleaning operations for enterprise datasets."""

    @staticmethod
    def detect_missing(df: pd.DataFrame) -> dict[str, int]:
        """Return count of missing values per column (only columns with >0 nulls)."""
        counts = df.isna().sum()
        return {str(col): int(cnt) for col, cnt in counts.items() if cnt > 0}

    @staticmethod
    def detect_duplicates(df: pd.DataFrame, subset: list[str] | None = None) -> int:
        """Return number of duplicate rows."""
        return int(df.duplicated(subset=subset).sum())

    @staticmethod
    def impute_missing(
        df: pd.DataFrame,
        strategy: Literal["mean", "median", "mode", "zero", "drop"] = "median",
        columns: list[str] | None = None,
    ) -> tuple[pd.DataFrame, int]:
        """Impute or drop missing values and return (cleaned_df, cells_filled)."""
        result = df.copy()
        target_cols = columns or [str(c) for c in result.columns]
        if strategy == "drop":
            before_nulls = int(result[target_cols].isna().sum().sum())
            result = result.dropna(subset=target_cols).reset_index(drop=True)
            return result, before_nulls

        filled = 0
        for col in target_cols:
            if col not in result.columns:
                continue
            null_mask = result[col].isna()
            null_count = int(null_mask.sum())
            if null_count == 0:
                continue

            if pd.api.types.is_numeric_dtype(result[col]):
                if strategy == "mean":
                    fill_val = float(result[col].mean())
                elif strategy == "median":
                    fill_val = float(result[col].median())
                elif strategy == "zero":
                    fill_val = 0.0
                else:
                    mode_vals = result[col].mode(dropna=True)
                    fill_val = float(mode_vals.iloc[0]) if not mode_vals.empty else 0.0
                result[col] = result[col].fillna(fill_val)
            else:
                mode_vals = result[col].mode(dropna=True)
                fill_str = str(mode_vals.iloc[0]) if not mode_vals.empty else "Unknown"
                result[col] = result[col].fillna(fill_str)
            filled += null_count
        return result, filled

    @staticmethod
    def remove_duplicates(
        df: pd.DataFrame, subset: list[str] | None = None, keep: Literal["first", "last"] = "first"
    ) -> tuple[pd.DataFrame, int]:
        """Drop duplicate rows and return (deduped_df, removed_count)."""
        before = len(df)
        cleaned = df.drop_duplicates(subset=subset, keep=keep).reset_index(drop=True)
        return cleaned, before - len(cleaned)

    @staticmethod
    def cap_outliers_iqr(
        df: pd.DataFrame, columns: list[str] | None = None, factor: float = 1.5
    ) -> tuple[pd.DataFrame, int]:
        """Winsorize numeric outliers outside [Q1 - factor*IQR, Q3 + factor*IQR]."""
        result = df.copy()
        num_cols = columns or [
            str(c) for c in result.select_dtypes(include=[np.number]).columns
        ]
        capped = 0
        for col in num_cols:
            if col not in result.columns or not pd.api.types.is_numeric_dtype(result[col]):
                continue
            q1 = float(result[col].quantile(0.25))
            q3 = float(result[col].quantile(0.75))
            iqr = q3 - q1
            if iqr <= 0:
                continue
            lower = q1 - factor * iqr
            upper = q3 + factor * iqr
            outliers = int(((result[col] < lower) | (result[col] > upper)).sum())
            if outliers > 0:
                result[col] = result[col].clip(lower=lower, upper=upper)
                capped += outliers
        return result, capped

    @classmethod
    def clean_standard(cls, df: pd.DataFrame) -> tuple[pd.DataFrame, CleaningReport]:
        """Run standard enterprise cleaning: strip strings, deduplicate, impute, and cap outliers."""
        initial_rows = len(df)
        working = df.copy()
        for col in working.select_dtypes(include=["object", "string"]).columns:
            working[col] = working[col].apply(
                lambda v: v.strip() if isinstance(v, str) else v
            )

        working, dups = cls.remove_duplicates(working)
        working, filled = cls.impute_missing(working, strategy="median")
        working, capped = cls.cap_outliers_iqr(working)
        return working, CleaningReport(
            initial_rows=initial_rows,
            final_rows=len(working),
            duplicates_removed=dups,
            missing_values_filled=filled,
            outliers_capped=capped,
        )
