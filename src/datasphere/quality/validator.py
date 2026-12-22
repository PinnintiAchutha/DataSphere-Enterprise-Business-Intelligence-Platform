"""Rule-based data validation engine."""

import re
from dataclasses import dataclass
from typing import Any

import pandas as pd


@dataclass
class ValidationOutcome:
    """Result of evaluating a single validation rule against a DataFrame."""

    rule_name: str
    column: str
    passed: bool
    failed_rows: int
    message: str


class DataValidationEngine:
    """Evaluates declarative validation rules (not_null, min, max, regex, allowed_values)."""

    @staticmethod
    def evaluate_rule(
        df: pd.DataFrame,
        *,
        rule_name: str,
        column: str,
        rule_type: str,
        parameters: dict[str, Any] | None = None,
    ) -> ValidationOutcome:
        """Evaluate a single validation rule on a DataFrame."""
        params = parameters or {}
        if column not in df.columns:
            return ValidationOutcome(
                rule_name=rule_name,
                column=column,
                passed=False,
                failed_rows=len(df),
                message=f"Column '{column}' is missing from dataset.",
            )

        series = df[column]
        failed = 0

        if rule_type == "not_null":
            failed = int(series.isna().sum())
        elif rule_type == "min":
            threshold = float(params["value"])
            failed = int((series.dropna() < threshold).sum())
        elif rule_type == "max":
            threshold = float(params["value"])
            failed = int((series.dropna() > threshold).sum())
        elif rule_type == "allowed_values":
            allowed = set(params.get("values", []))
            failed = int((~series.dropna().isin(allowed)).sum())
        elif rule_type == "regex":
            pattern = re.compile(str(params["pattern"]))
            failed = int(
                (~series.dropna().astype(str).apply(lambda v: bool(pattern.match(v)))).sum()
            )
        else:
            return ValidationOutcome(
                rule_name=rule_name,
                column=column,
                passed=False,
                failed_rows=0,
                message=f"Unknown rule type '{rule_type}'.",
            )

        return ValidationOutcome(
            rule_name=rule_name,
            column=column,
            passed=failed == 0,
            failed_rows=failed,
            message="Passed" if failed == 0 else f"{failed} row(s) violated {rule_type} rule.",
        )

    @classmethod
    def validate_all(
        cls, df: pd.DataFrame, rules: list[dict[str, Any]]
    ) -> dict[str, Any]:
        """Run all validation rules and return aggregated pass/fail report."""
        outcomes = [
            cls.evaluate_rule(
                df,
                rule_name=r["name"],
                column=r["column"],
                rule_type=r["rule_type"],
                parameters=r.get("parameters"),
            )
            for r in rules
        ]
        passed_all = all(o.passed for o in outcomes)
        return {
            "passed": passed_all,
            "total_rules": len(outcomes),
            "failed_rules": sum(1 for o in outcomes if not o.passed),
            "results": [
                {
                    "rule_name": o.rule_name,
                    "column": o.column,
                    "passed": o.passed,
                    "failed_rows": o.failed_rows,
                    "message": o.message,
                }
                for o in outcomes
            ],
        }
