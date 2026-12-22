"""Thread-safe sliding-window rate limiter for API and auth endpoints."""

import threading
import time
from collections import defaultdict, deque

from datasphere.core.exceptions import RateLimitError


class SlidingWindowRateLimiter:
    """In-memory sliding-window rate limiter keyed by client IP or user ID."""

    def __init__(self, max_requests: int = 120, window_seconds: int = 60) -> None:
        self._max_requests = max_requests
        self._window_seconds = window_seconds
        self._requests: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str) -> int:
        """Record a request for `key` and return remaining quota, or raise RateLimitError."""
        now = time.monotonic()
        cutoff = now - self._window_seconds
        with self._lock:
            bucket = self._requests[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= self._max_requests:
                raise RateLimitError(
                    "Rate limit exceeded. Please retry later.",
                    details={
                        "limit": self._max_requests,
                        "window_seconds": self._window_seconds,
                    },
                )
            bucket.append(now)
            return self._max_requests - len(bucket)

    def reset(self, key: str | None = None) -> None:
        """Reset rate-limit counters for one key or all keys."""
        with self._lock:
            if key is None:
                self._requests.clear()
            else:
                self._requests.pop(key, None)
