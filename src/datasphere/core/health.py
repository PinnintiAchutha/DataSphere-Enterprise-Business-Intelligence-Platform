"""System health check registry and diagnostics."""

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any


@dataclass
class ComponentHealth:
    """Health status for an individual subsystem."""

    name: str
    healthy: bool
    latency_ms: float = 0.0
    details: dict[str, Any] = field(default_factory=dict)


HealthCheckFn = Callable[[], ComponentHealth]


class HealthRegistry:
    """Registry of subsystem health checks for readiness and liveness probes."""

    def __init__(self) -> None:
        self._checks: dict[str, HealthCheckFn] = {}

    def register(self, name: str, fn: HealthCheckFn) -> None:
        """Register a named health check callable."""
        self._checks[name] = fn

    def run_all(self) -> dict[str, Any]:
        """Execute all registered health checks and aggregate status."""
        results: list[dict[str, Any]] = []
        overall_healthy = True
        for name, check_fn in self._checks.items():
            try:
                status = check_fn()
                if not status.healthy:
                    overall_healthy = False
                results.append(
                    {
                        "name": status.name,
                        "status": "healthy" if status.healthy else "unhealthy",
                        "latency_ms": round(status.latency_ms, 2),
                        "details": status.details,
                    }
                )
            except Exception as exc:
                overall_healthy = False
                results.append(
                    {
                        "name": name,
                        "status": "unhealthy",
                        "latency_ms": 0.0,
                        "details": {"error": str(exc)},
                    }
                )

        return {
            "status": "healthy" if overall_healthy else "degraded",
            "timestamp": datetime.now(UTC).isoformat(),
            "components": results,
        }
