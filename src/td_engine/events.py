"""Event bus for pub-sub messaging between components."""

from typing import Callable, Any
from collections import defaultdict


class EventBus:
    """Synchronous, deterministic event bus for pub-sub communication."""

    def __init__(self) -> None:
        self._subscribers: dict[str, list[Callable[[Any], None]]] = defaultdict(list)

    def on(self, topic: str, fn: Callable[[Any], None]) -> None:
        """
        Subscribe to a topic.
        
        Args:
            topic: The event topic to subscribe to
            fn: Callback function to invoke when event is emitted
        """
        self._subscribers[topic].append(fn)

    def emit(self, topic: str, payload: Any = None) -> None:
        """
        Emit an event to all subscribers.
        
        Events are delivered synchronously and deterministically
        in subscription order.
        
        Args:
            topic: The event topic to emit
            payload: Optional data to pass to subscribers
        """
        for fn in self._subscribers[topic]:
            fn(payload)

    def clear(self, topic: str | None = None) -> None:
        """
        Clear subscribers.
        
        Args:
            topic: If provided, clear only this topic. Otherwise clear all.
        """
        if topic is not None:
            self._subscribers[topic].clear()
        else:
            self._subscribers.clear()
