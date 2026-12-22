"""Lightweight in-process domain event bus for decoupled module communication."""

from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from datasphere.core.logging import get_logger

logger = get_logger("core.events")


@dataclass(frozen=True)
class DomainEvent:
    """Immutable domain event payload."""

    event_type: str
    payload: dict[str, Any] = field(default_factory=dict)
    event_id: str = field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = field(default_factory=lambda: datetime.now(UTC))
    tenant_id: str | None = None
    actor_id: str | None = None


EventHandler = Callable[[DomainEvent], None]


class EventBus:
    """Synchronous publish/subscribe event bus for local domain events."""

    def __init__(self) -> None:
        self._subscribers: dict[str, list[EventHandler]] = defaultdict(list)
        self._history: list[DomainEvent] = []

    def subscribe(self, event_type: str, handler: EventHandler) -> None:
        """Register a handler for a specific event type (or '*' for all)."""
        if handler not in self._subscribers[event_type]:
            self._subscribers[event_type].append(handler)

    def unsubscribe(self, event_type: str, handler: EventHandler) -> None:
        """Remove a previously registered handler."""
        handlers = self._subscribers.get(event_type, [])
        if handler in handlers:
            handlers.remove(handler)

    def publish(self, event: DomainEvent) -> int:
        """Publish an event to matching subscribers and return invocation count."""
        self._history.append(event)
        if len(self._history) > 1000:
            self._history = self._history[-1000:]

        handlers = list(self._subscribers.get(event.event_type, []))
        handlers.extend(self._subscribers.get("*", []))
        invoked = 0
        for handler in handlers:
            try:
                handler(event)
                invoked += 1
            except Exception as exc:
                logger.exception(
                    "Event handler failed for %s: %s", event.event_type, exc
                )
        return invoked

    def recent_events(self, limit: int = 50) -> list[DomainEvent]:
        """Return the most recent domain events."""
        return list(reversed(self._history[-limit:]))

    def clear(self) -> None:
        """Clear subscribers and event history (primarily for testing)."""
        self._subscribers.clear()
        self._history.clear()


_global_event_bus = EventBus()


def get_event_bus() -> EventBus:
    """Return the singleton in-process EventBus."""
    return _global_event_bus
