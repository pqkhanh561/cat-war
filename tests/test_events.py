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
