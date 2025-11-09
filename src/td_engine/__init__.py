"""
TD Engine - A headless, SOLID tower-defense engine in Python.

Provides deterministic model with pluggable view architecture.
"""

__version__ = "0.1.0"

# Export event versioning constants and helpers
from .events import (
    EVENT_VERSION,
    TOPIC_ENEMY_DIED,
    TOPIC_TOWER_SPAWN_PROJECTILE,
    TOPIC_PROJECTILE_HIT,
    create_event_payload,
    is_versioned_payload,
    extract_event_data,
)

__all__ = [
    "EVENT_VERSION",
    "TOPIC_ENEMY_DIED",
    "TOPIC_TOWER_SPAWN_PROJECTILE",
    "TOPIC_PROJECTILE_HIT",
    "create_event_payload",
    "is_versioned_payload",
    "extract_event_data",
]
