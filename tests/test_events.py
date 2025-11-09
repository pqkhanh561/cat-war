"""Tests for events.py module."""

import pytest
from td_engine.events import EventBus


def test_event_bus_subscription():
    """Test that subscribers receive emitted events."""
    bus = EventBus()
    received = []
    
    def handler(payload):
        received.append(payload)
    
    bus.on("test.event", handler)
    bus.emit("test.event", "hello")
    
    assert len(received) == 1
    assert received[0] == "hello"


def test_event_bus_multiple_subscribers():
    """Test that multiple subscribers receive the same event."""
    bus = EventBus()
    results = []
    
    def handler1(payload):
        results.append(f"h1:{payload}")
    
    def handler2(payload):
        results.append(f"h2:{payload}")
    
    bus.on("multi", handler1)
    bus.on("multi", handler2)
    bus.emit("multi", "data")
    
    assert len(results) == 2
    assert "h1:data" in results
    assert "h2:data" in results


def test_event_bus_deterministic_order():
    """Test that events are delivered in subscription order."""
    bus = EventBus()
    order = []
    
    bus.on("order", lambda p: order.append(1))
    bus.on("order", lambda p: order.append(2))
    bus.on("order", lambda p: order.append(3))
    
    bus.emit("order")
    
    assert order == [1, 2, 3]


def test_event_bus_no_subscribers():
    """Test that emitting to no subscribers doesn't error."""
    bus = EventBus()
    bus.emit("nonexistent", "payload")  # Should not raise


def test_event_bus_clear_topic():
    """Test clearing subscribers for a specific topic."""
    bus = EventBus()
    received = []
    
    bus.on("clear_me", lambda p: received.append(p))
    bus.clear("clear_me")
    bus.emit("clear_me", "should not appear")
    
    assert len(received) == 0


def test_event_bus_clear_all():
    """Test clearing all subscribers."""
    bus = EventBus()
    received = []
    
    bus.on("topic1", lambda p: received.append(p))
    bus.on("topic2", lambda p: received.append(p))
    bus.clear()
    
    bus.emit("topic1", "x")
    bus.emit("topic2", "y")
    
    assert len(received) == 0


def test_event_bus_off():
    """Test unsubscribing from a topic."""
    bus = EventBus()
    received = []
    
    def handler(payload):
        received.append(payload)
    
    bus.on("test.off", handler)
    bus.emit("test.off", "first")
    
    bus.off("test.off", handler)
    bus.emit("test.off", "second")
    
    # Should only receive the first emission
    assert len(received) == 1
    assert received[0] == "first"


def test_event_bus_off_not_subscribed():
    """Test that off() raises ValueError if handler not subscribed."""
    bus = EventBus()
    
    def handler(payload):
        pass
    
    with pytest.raises(ValueError, match="not subscribed"):
        bus.off("nonexistent", handler)


def test_event_bus_off_multiple_handlers():
    """Test unsubscribing one handler doesn't affect others."""
    bus = EventBus()
    results = []
    
    def handler1(payload):
        results.append("h1")
    
    def handler2(payload):
        results.append("h2")
    
    bus.on("multi", handler1)
    bus.on("multi", handler2)
    
    bus.off("multi", handler1)
    bus.emit("multi", None)
    
    # Only handler2 should receive the event
    assert results == ["h2"]


# ===============================
# Event Versioning Tests (TICKET-012)
# ===============================

def test_create_event_payload_minimal():
    """Test creating event payload with just data."""
    from td_engine.events import create_event_payload, EVENT_VERSION
    
    data = {"some": "data"}
    payload = create_event_payload(data)
    
    assert payload["event_version"] == EVENT_VERSION
    assert payload["data"] == data
    assert "timestamp" not in payload
    assert "seed" not in payload


def test_create_event_payload_with_timestamp():
    """Test creating event payload with timestamp."""
    from td_engine.events import create_event_payload
    
    data = "test_data"
    payload = create_event_payload(data, timestamp=12.5)
    
    assert payload["data"] == data
    assert payload["timestamp"] == 12.5


def test_create_event_payload_with_seed():
    """Test creating event payload with seed."""
    from td_engine.events import create_event_payload
    
    data = 42
    payload = create_event_payload(data, seed=999)
    
    assert payload["data"] == data
    assert payload["seed"] == 999


def test_create_event_payload_with_all_fields():
    """Test creating event payload with all optional fields."""
    from td_engine.events import create_event_payload
    
    data = [1, 2, 3]
    payload = create_event_payload(
        data,
        timestamp=100.0,
        seed=12345,
        event_version="2.0.0"
    )
    
    assert payload["event_version"] == "2.0.0"
    assert payload["data"] == data
    assert payload["timestamp"] == 100.0
    assert payload["seed"] == 12345


def test_is_versioned_payload():
    """Test identifying versioned payloads."""
    from td_engine.events import is_versioned_payload, create_event_payload
    
    # Versioned payload
    versioned = create_event_payload("data")
    assert is_versioned_payload(versioned) is True
    
    # Raw payloads
    assert is_versioned_payload("string") is False
    assert is_versioned_payload(42) is False
    assert is_versioned_payload(None) is False
    assert is_versioned_payload({"no_version": True}) is False


def test_extract_event_data_from_versioned():
    """Test extracting data from versioned payload."""
    from td_engine.events import extract_event_data, create_event_payload
    
    original_data = {"key": "value"}
    payload = create_event_payload(original_data, timestamp=5.0)
    
    extracted = extract_event_data(payload)
    assert extracted == original_data


def test_extract_event_data_from_raw():
    """Test extracting data from raw (unversioned) payload for backward compatibility."""
    from td_engine.events import extract_event_data
    
    raw_data = "raw_string"
    extracted = extract_event_data(raw_data)
    assert extracted == raw_data


def test_event_bus_with_versioned_payload():
    """Test EventBus works with versioned payloads."""
    from td_engine.events import create_event_payload, extract_event_data
    
    bus = EventBus()
    received = []
    
    def handler(payload):
        data = extract_event_data(payload)
        received.append(data)
    
    bus.on("test", handler)
    
    # Emit versioned payload
    payload = create_event_payload("test_data", timestamp=10.0, seed=42)
    bus.emit("test", payload)
    
    assert len(received) == 1
    assert received[0] == "test_data"


def test_event_constants_defined():
    """Test that event topic constants are defined."""
    from td_engine.events import (
        TOPIC_ENEMY_DIED,
        TOPIC_TOWER_SPAWN_PROJECTILE,
        TOPIC_PROJECTILE_HIT
    )
    
    assert TOPIC_ENEMY_DIED == "enemy.died"
    assert TOPIC_TOWER_SPAWN_PROJECTILE == "tower.spawn_projectile"
    assert TOPIC_PROJECTILE_HIT == "projectile.hit"


def test_versioned_payload_in_real_scenario():
    """Test versioned payload in a realistic game scenario."""
    from td_engine.events import create_event_payload, extract_event_data, TOPIC_ENEMY_DIED
    from td_engine.core import Vec2
    
    bus = EventBus()
    events_received = []
    
    def on_enemy_died(payload):
        data = extract_event_data(payload)
        if isinstance(payload, dict) and "timestamp" in payload:
            events_received.append({
                "enemy_pos": data.get("pos"),
                "timestamp": payload["timestamp"],
                "seed": payload.get("seed")
            })
        else:
            events_received.append({"enemy_pos": data.get("pos")})
    
    bus.on(TOPIC_ENEMY_DIED, on_enemy_died)
    
    # Emit with versioning
    enemy_data = {"pos": Vec2(10, 20), "id": "enemy1"}
    payload = create_event_payload(enemy_data, timestamp=5.5, seed=42)
    bus.emit(TOPIC_ENEMY_DIED, payload)
    
    assert len(events_received) == 1
    assert events_received[0]["timestamp"] == 5.5
    assert events_received[0]["seed"] == 42
    assert events_received[0]["enemy_pos"].x == 10
