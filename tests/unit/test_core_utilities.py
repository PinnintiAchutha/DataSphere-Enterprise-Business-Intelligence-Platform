"""Unit tests for core cache, pagination, event bus, and health checks."""

import time

from datasphere.core.cache import CacheManager, InMemoryCache
from datasphere.core.events import DomainEvent, EventBus
from datasphere.core.health import ComponentHealth, HealthRegistry
from datasphere.core.pagination import PageParams, paginate_sequence


def test_in_memory_cache_set_get_and_ttl() -> None:
    """InMemoryCache should store, evict LRU, and expire entries past TTL."""
    cache = InMemoryCache(max_size=2, default_ttl=60)
    cache.set("a", 1)
    cache.set("b", 2)
    assert cache.get("a") == 1
    cache.set("c", 3)  # evicts "b" (least recently used)
    assert cache.get("b") is None
    assert cache.get("c") == 3

    cache.set("short", "val", ttl=0)
    time.sleep(0.02)
    assert cache.get("short") is None


def test_cache_manager_memory_fallback() -> None:
    """CacheManager should fall back cleanly to memory when Redis is disabled."""
    mgr = CacheManager(redis_enabled=False, default_ttl=30)
    assert mgr.backend_name == "memory"
    mgr.set("kpi:rev", {"total": 125000})
    assert mgr.get("kpi:rev") == {"total": 125000}
    assert mgr.delete("kpi:rev") is True
    assert mgr.get("kpi:rev") is None


def test_paginate_sequence() -> None:
    """paginate_sequence should slice items and compute accurate metadata."""
    items = list(range(1, 56))
    params = PageParams(page=2, page_size=20)
    assert params.offset == 20
    assert params.limit == 20

    res = paginate_sequence(items, page=2, page_size=20)
    assert res.items == list(range(21, 41))
    assert res.meta.total_items == 55
    assert res.meta.total_pages == 3
    assert res.meta.has_next is True
    assert res.meta.has_previous is True


def test_event_bus_publish_and_wildcard() -> None:
    """EventBus should deliver events to exact and wildcard subscribers."""
    bus = EventBus()
    received: list[str] = []

    bus.subscribe("dataset.uploaded", lambda e: received.append(f"exact:{e.payload['name']}"))
    bus.subscribe("*", lambda e: received.append(f"all:{e.event_type}"))

    count = bus.publish(DomainEvent(event_type="dataset.uploaded", payload={"name": "sales.csv"}))
    assert count == 2
    assert received == ["exact:sales.csv", "all:dataset.uploaded"]
    assert len(bus.recent_events()) == 1


def test_health_registry() -> None:
    """HealthRegistry should aggregate healthy and failing components."""
    reg = HealthRegistry()
    reg.register("db", lambda: ComponentHealth(name="db", healthy=True, latency_ms=1.2))
    reg.register("cache", lambda: ComponentHealth(name="cache", healthy=False, details={"err": "down"}))

    summary = reg.run_all()
    assert summary["status"] == "degraded"
    assert len(summary["components"]) == 2
