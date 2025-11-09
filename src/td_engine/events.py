"""
Event bus for pub-sub messaging between components.

Event Payload Versioning
=========================

EVENT_VERSION: str
    Semantic version of event payload schema (e.g., "1.0.0")
    Increment when making breaking changes to event payload structure.
    
    Version History:
    - 1.0.0: Initial event schema with basic payloads
    - 1.1.0: Added timestamp and seed fields for determinism events

Determinism Fields (Optional)
==============================

For events that affect game state or need replay support:
    - timestamp: float (game time in seconds when event occurred)
    - seed: int (random seed for reproducibility, if applicable)

These fields enable:
- Replaying event sequences deterministically
- Debugging temporal issues
- Time-travel debugging
- Recording and analyzing gameplay

Standard Event Topics & Payloads
=================================

enemy.died
----------
Emitted when an enemy is killed.
Payload: Enemy object with:
    - id: str (if added in future)
    - pos: Vec2 (position at death)
    - bounty: int (gold reward, if added in future)
    - Current: The entire Enemy instance

For deterministic payloads, wrap in dict:
    {
        "event_version": "1.1.0",
        "timestamp": 12.345,
        "seed": 42,
        "enemy": enemy_instance
    }

tower.spawn_projectile
----------------------
Emitted when a tower spawns a projectile (optional, not currently used).
Payload: dict with:
    - event_version: str
    - timestamp: float
    - tower_pos: Vec2
    - target_pos: Vec2
    - damage: float
    - projectile_type: str

projectile.hit
--------------
Emitted when a projectile hits a target (optional, not currently used).
Payload: dict with:
    - event_version: str
    - timestamp: float
    - pos: Vec2
    - damage: float
    - target_id: str (if added)

Usage Example
=============

    bus = EventBus()
    
    # Subscribe to events
    def on_enemy_died(enemy):
        print(f"Enemy died at {enemy.pos}")
    
    bus.on("enemy.died", on_enemy_died)
    
    # Emit events (simple)
    bus.emit("enemy.died", enemy_instance)
    
    # Emit events (deterministic with metadata)
    bus.emit("enemy.died", {
        "event_version": EVENT_VERSION,
        "timestamp": world.time,
        "seed": world.seed,
        "enemy": enemy_instance
    })
    
    # Unsubscribe when done
    bus.off("enemy.died", on_enemy_died)
"""

from typing import Callable, Any
from collections import defaultdict

# Event payload schema version
# Increment when making breaking changes to event payload structure
EVENT_VERSION = "1.1.0"

# Topic constants for type safety and refactoring
TOPIC_ENEMY_DIED = "enemy.died"
TOPIC_TOWER_SPAWN_PROJECTILE = "tower.spawn_projectile"
TOPIC_PROJECTILE_HIT = "projectile.hit"


def create_event_payload(
    data: Any,
    timestamp: float | None = None,
    seed: int | None = None,
    event_version: str = EVENT_VERSION
) -> dict[str, Any]:
    """
    Create a versioned event payload with optional determinism fields.
    
    Args:
        data: The primary event data (e.g., enemy instance, damage amount)
        timestamp: Game time in seconds when event occurred
        seed: Random seed for reproducibility
        event_version: Schema version (defaults to current EVENT_VERSION)
    
    Returns:
        Dict with event_version and optional timestamp/seed fields
    
    Example:
        payload = create_event_payload(
            enemy_instance,
            timestamp=12.5,
            seed=42
        )
        bus.emit("enemy.died", payload)
    """
    payload: dict[str, Any] = {
        "event_version": event_version,
        "data": data
    }
    if timestamp is not None:
        payload["timestamp"] = timestamp
    if seed is not None:
        payload["seed"] = seed
    return payload


def is_versioned_payload(payload: Any) -> bool:
    """
    Check if a payload is a versioned event payload dict.
    
    Args:
        payload: The payload to check
    
    Returns:
        True if payload is a dict with "event_version" key
    """
    return isinstance(payload, dict) and "event_version" in payload


def extract_event_data(payload: Any) -> Any:
    """
    Extract the primary data from an event payload.
    
    If payload is a versioned dict, returns the "data" field.
    Otherwise returns the payload itself (for backward compatibility).
    
    Args:
        payload: The event payload (versioned or raw)
    
    Returns:
        The primary event data
    
    Example:
        # In a subscriber:
        def on_enemy_died(payload):
            enemy = extract_event_data(payload)
            print(f"Enemy died at {enemy.pos}")
    """
    if is_versioned_payload(payload):
        return payload["data"]
    return payload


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

    def off(self, topic: str, fn: Callable[[Any], None]) -> None:
        """
        Unsubscribe from a topic.
        
        Args:
            topic: The event topic to unsubscribe from
            fn: The callback function to remove
        
        Raises:
            ValueError: If fn is not subscribed to the topic
        """
        if fn in self._subscribers[topic]:
            self._subscribers[topic].remove(fn)
        else:
            raise ValueError(f"Function {fn} not subscribed to topic '{topic}'")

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
