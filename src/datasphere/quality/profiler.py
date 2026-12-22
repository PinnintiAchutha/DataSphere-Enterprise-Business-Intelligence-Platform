"""Data quality profiling and scoring engine."""

from typing import Any

import pandas as pd
from sqlalchemy.orm import Session

from datasphere.database.models import DataQualityReport


class DataQualityMonitor:
    """Computes completeness, uniqueness, validity, and column-level profiles."""

    @staticmethod
    def profile_dataframe(df: pd.DataFrame) -> dict[str, Any]:
        """Compute comprehensive data quality metrics for a DataFrame."""
        total_rows = len(df)
        total_cols = len(df.columns)
        total_cells = max(1, total_rows * total_cols)

        missing_cells = int(df.isna().sum().sum())
        duplicate_rows = int(df.duplicated().sum())

        completeness = round(((total_cells - missing_cells) / total_cells) * 100.0, 2)
        uniqueness = (
            round(((total_rows - duplicate_rows) / total_rows) * 100.0, 2)
            if total_rows > 0
            else 100.0
        )

        issues: list[dict[str, Any]] = []
        for col in df.columns:
            col_nulls = int(df[col].isna().sum())
            if col_nulls > 0:
                issues.append(
                    {
                        "column": str(col),
                        "issue_type": "missing_values",
                        "count": col_nulls,
                        "severity": "warning" if col_nulls / max(1, total_rows) < 0.1 else "critical",
                    }
                )
        if duplicate_rows > 0:
            issues.append(
                {
                    "column": "*",
                    "issue_type": "duplicate_rows",
                    "count": duplicate_rows,
                    "severity": "warning",
                }
            )

        validity = round(max(0.0, 100.0 - len(issues) * 4.0), 2)
        overall = round((completeness * 0.45) + (uniqueness * 0.30) + (validity * 0.25), 2)

        return {
            "overall_score": overall,
            "completeness_score": completeness,
            "uniqueness_score": uniqueness,
            "validity_score": validity,
            "missing_cells": missing_cells,
            "duplicate_rows": duplicate_rows,
            "issues": issues,
        }

    @classmethod
    def assess_and_persist(
        cls,
        session: Session,
        *,
        tenant_id: str,
        dataset_id: str,
        df: pd.DataFrame,
    ) -> DataQualityReport:
        """Profile DataFrame and save DataQualityReport to the database."""
        metrics = cls.profile_dataframe(df)
        report = DataQualityReport(
            tenant_id=tenant_id,
            dataset_id=dataset_id,
            overall_score=metrics["overall_score"],
            completeness_score=metrics["completeness_score"],
            uniqueness_score=metrics["uniqueness_score"],
            validity_score=metrics["validity_score"],
            missing_cells=metrics["missing_cells"],
            duplicate_rows=metrics["duplicate_rows"],
            issues_json=metrics["issues"],
        )
        session.add(report)
        session.flush()
        return report
