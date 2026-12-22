"""Targeted unit tests covering cache eviction, notifications, validation rules, and query builder."""

import pandas as pd

from datasphere.bi import QueryBuilderService
from datasphere.core.cache import CacheManager, InMemoryCache
from datasphere.core.config import Settings
from datasphere.core.constants import NotificationSeverity
from datasphere.database.seed import seed_database
from datasphere.database.session import DatabaseManager
from datasphere.notifications.service import NotificationService
from datasphere.quality.validator import DataValidationEngine
from datasphere.services import DatasetRepository


def test_cache_eviction_and_clear() -> None:
    """InMemoryCache and CacheManager should clear, report stats, and handle deletes."""
    mem = InMemoryCache(max_size=2, default_ttl=60)
    mem.set("k1", "v1")
    mem.set("k2", "v2")
    assert mem.stats()["size"] == 2
    assert mem.delete("k1") is True
    assert mem.delete("missing") is False
    mem.clear()
    assert mem.stats()["size"] == 0

    mgr = CacheManager(redis_enabled=True, redis_url="redis://127.0.0.1:1/0", default_ttl=10)
    assert mgr.backend_name == "memory"  # graceful fallback when Redis unavailable
    mgr.set("a", {"ok": True})
    assert mgr.get("a") == {"ok": True}
    mgr.clear()
    assert mgr.get("a") is None


def test_notifications_mark_all_read_and_validation_rules(test_settings: Settings) -> None:
    """NotificationService.mark_all_read and DataValidationEngine rules should cover all branches."""
    db = DatabaseManager(test_settings)
    db.create_all()
    notif = NotificationService()

    with db.session_scope() as session:
        seed = seed_database(session)
        tid = seed["tenant_id"]
        for i in range(3):
            notif.create(
                session,
                tenant_id=tid,
                title=f"Alert {i}",
                message="Threshold crossed",
                severity=NotificationSeverity.WARNING,
            )
        updated = notif.mark_all_read(session, tid)
        assert updated == 3

        repo = DatasetRepository()
        assert repo.list_by_workspace(session, tid, seed["workspace_id"]) == []

    df = pd.DataFrame({"code": ["AB-12", "AB-34", None], "val": [5, 15, 25]})
    res = DataValidationEngine.validate_all(
        df,
        [
            {"name": "not_null_code", "column": "code", "rule_type": "not_null"},
            {"name": "max_val", "column": "val", "rule_type": "max", "parameters": {"value": 20}},
            {"name": "regex_code", "column": "code", "rule_type": "regex", "parameters": {"pattern": r"^AB-\d+$"}},
            {"name": "missing_col", "column": "nope", "rule_type": "not_null"},
            {"name": "bad_rule", "column": "val", "rule_type": "unknown_type"},
        ],
    )
    assert res["passed"] is False
    assert res["failed_rules"] == 4


def test_query_builder_column_projection(test_settings: Settings) -> None:
    """QueryBuilderService should support column projection without aggregation."""
    db = DatabaseManager(test_settings)
    db.create_all()
    qb = QueryBuilderService()

    with db.session_scope() as session:
        seed = seed_database(session)
        res = qb.execute_query(
            session,
            seed["tenant_id"],
            {"source": "warehouse:dw_fact_sales", "columns": ["order_id", "region", "revenue"], "limit": 5},
        )
        assert res["row_count"] == 5
        assert res["columns"] == ["order_id", "region", "revenue"]
