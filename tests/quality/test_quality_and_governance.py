"""Tests for DataQualityMonitor, DataValidationEngine, and GovernanceService."""

import pandas as pd

from datasphere.core.config import Settings
from datasphere.database.seed import seed_database
from datasphere.database.session import DatabaseManager
from datasphere.quality.governance import GovernanceService
from datasphere.quality.profiler import DataQualityMonitor
from datasphere.quality.validator import DataValidationEngine


def test_quality_profiler_and_validation_engine() -> None:
    """DataQualityMonitor & DataValidationEngine should score quality and evaluate rules."""
    df = pd.DataFrame(
        {
            "order_id": ["ORD-1", "ORD-2", "ORD-3"],
            "revenue": [150.0, -10.0, 300.0],
            "region": ["NA", "EU", "US"],
        }
    )
    profile = DataQualityMonitor.profile_dataframe(df)
    assert profile["overall_score"] == 100.0

    validation = DataValidationEngine.validate_all(
        df,
        [
            {"name": "non_negative_rev", "column": "revenue", "rule_type": "min", "parameters": {"value": 0}},
            {"name": "valid_region", "column": "region", "rule_type": "allowed_values", "parameters": {"values": ["NA", "EU"]}},
        ],
    )
    assert validation["passed"] is False
    assert validation["failed_rules"] == 2


def test_governance_pii_and_lineage(test_settings: Settings) -> None:
    """GovernanceService should detect PII columns and persist lineage edges."""
    db = DatabaseManager(test_settings)
    db.create_all()

    df = pd.DataFrame(
        {
            "customer_id": ["C1", "C2", "C3"],
            "contact": ["a@example.com", "b@example.com", "c@example.com"],
            "revenue": [100, 200, 300],
        }
    )
    pii = GovernanceService.scan_pii_columns(df)
    assert any(item["column"] == "contact" for item in pii)

    with db.session_scope() as session:
        seed = seed_database(session)
        GovernanceService.record_lineage(
            session,
            tenant_id=seed["tenant_id"],
            source_type="dataset",
            source_id="ds-raw-1",
            target_type="warehouse_table",
            target_id="dw_fact_sales",
            transformation_name="clean_and_load_sales",
        )
        graph = GovernanceService.get_lineage_for_entity(
            session, seed["tenant_id"], "dw_fact_sales"
        )
        assert len(graph["upstream"]) == 1
