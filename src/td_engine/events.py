"""
Event bus for pub-sub messaging between components.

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

tower.spawn_projectile
----------------------
Emitted when a tower spawns a projectile (optional, not currently used).
Payload: dict with:
    - tower_pos: Vec2
    - target_pos: Vec2
    - damage: float
    - projectile_type: str

projectile.hit
--------------
Emitted when a projectile hits a target (optional, not currently used).
Payload: dict with:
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
    
    # Emit events
    bus.emit("enemy.died", enemy_instance)
    
    # Unsubscribe when done
    bus.off("enemy.died", on_enemy_died)
"""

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
