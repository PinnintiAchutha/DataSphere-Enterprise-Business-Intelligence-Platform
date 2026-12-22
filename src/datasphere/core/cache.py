"""Local caching layer with optional Redis backend and in-memory LRU/TTL fallback."""

import json
import threading
import time
from collections import OrderedDict
from typing import Any

from datasphere.core.logging import get_logger

logger = get_logger("core.cache")


class InMemoryCache:
    """Thread-safe in-memory TTL + LRU cache requiring zero external services."""

    def __init__(self, max_size: int = 1024, default_ttl: int = 300) -> None:
        self._max_size = max_size
        self._default_ttl = default_ttl
        self._store: OrderedDict[str, tuple[Any, float]] = OrderedDict()
        self._lock = threading.RLock()

    def get(self, key: str) -> Any | None:
        """Retrieve a cached value if present and not expired."""
        with self._lock:
            item = self._store.get(key)
            if item is None:
                return None
            value, expires_at = item
            if time.monotonic() > expires_at:
                del self._store[key]
                return None
            self._store.move_to_end(key)
            return value

    def set(self, key: str, value: Any, ttl: int | None = None) -> None:
        """Store a value with an optional TTL in seconds."""
        effective_ttl = ttl if ttl is not None else self._default_ttl
        expires_at = time.monotonic() + effective_ttl
        with self._lock:
            if key in self._store:
                self._store.move_to_end(key)
            self._store[key] = (value, expires_at)
            while len(self._store) > self._max_size:
                self._store.popitem(last=False)

    def delete(self, key: str) -> bool:
        """Delete a key from cache; return True if it existed."""
        with self._lock:
            return self._store.pop(key, None) is not None

    def clear(self) -> None:
        """Remove all entries from cache."""
        with self._lock:
            self._store.clear()

    def stats(self) -> dict[str, int]:
        """Return current cache size and capacity."""
        with self._lock:
            now = time.monotonic()
            expired = [k for k, (_, exp) in self._store.items() if now > exp]
            for k in expired:
                del self._store[k]
            return {"size": len(self._store), "max_size": self._max_size}


class CacheManager:
    """Unified cache facade supporting optional Redis with automatic in-memory fallback."""

    def __init__(
        self,
        *,
        redis_enabled: bool = False,
        redis_url: str = "redis://localhost:6379/0",
        default_ttl: int = 300,
    ) -> None:
        self._default_ttl = default_ttl
        self._memory = InMemoryCache(default_ttl=default_ttl)
        self._redis: Any | None = None
        if redis_enabled:
            self._init_redis(redis_url)

    def _init_redis(self, redis_url: str) -> None:
        try:
            import redis

            client = redis.Redis.from_url(redis_url, decode_responses=True)
            client.ping()
            self._redis = client
            logger.info("Connected to Redis cache")
        except Exception as exc:
            logger.warning("Redis unavailable (%s); using in-memory cache", exc)
            self._redis = None

    @property
    def backend_name(self) -> str:
        """Return active cache backend identifier."""
        return "redis" if self._redis is not None else "memory"

    def get(self, key: str) -> Any | None:
        """Get JSON-deserialized value from Redis or in-memory cache."""
        if self._redis is not None:
            try:
                raw = self._redis.get(key)
                return json.loads(raw) if raw is not None else None
            except Exception:
                return self._memory.get(key)
        return self._memory.get(key)

    def set(self, key: str, value: Any, ttl: int | None = None) -> None:
        """Set value in Redis (if active) and in-memory cache."""
        effective_ttl = ttl if ttl is not None else self._default_ttl
        if self._redis is not None:
            try:
                self._redis.setex(key, effective_ttl, json.dumps(value, default=str))
                return
            except Exception:
                pass
        self._memory.set(key, value, ttl=effective_ttl)

    def delete(self, key: str) -> bool:
        """Delete key from active cache backend."""
        if self._redis is not None:
            try:
                return bool(self._redis.delete(key))
            except Exception:
                pass
        return self._memory.delete(key)

    def clear(self) -> None:
        """Clear in-memory cache (and Redis DB if active)."""
        if self._redis is not None:
            try:
                self._redis.flushdb()
            except Exception:
                pass
        self._memory.clear()
