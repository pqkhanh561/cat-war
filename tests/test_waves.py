"""Tests for wave scheduling system."""

import json
import random
import tempfile
from pathlib import Path

import pytest

from td_engine.waves import WaveScheduler, SpawnEvent


class MockRng:
    """Mock random number generator for testing."""
    
    def __init__(self, seed: int = 42):
        self._rng = random.Random(seed)
    
    def random(self) -> float:
        return self._rng.random()
    
    def randint(self, a: int, b: int) -> int:
        return self._rng.randint(a, b)
    
    def choice(self, seq: list):
        return self._rng.choice(seq)
    
    def shuffle(self, seq: list) -> None:
        self._rng.shuffle(seq)


def test_spawn_event_from_dict_regular():
    """Test creating SpawnEvent from regular spawn format."""
    data = {"t": 5.0, "spawn": "grunt", "count": 10, "spacing": 0.5, "lane": "center"}
    event = SpawnEvent.from_dict(data)
    
    assert event.t == 5.0
    assert event.enemy_type == "grunt"
    assert event.count == 10
    assert event.spacing == 0.5
    assert event.lane == "center"


def test_spawn_event_from_dict_boss():
    """Test creating SpawnEvent from boss format (single enemy)."""
    data = {"t": 20.0, "boss": "ogre_king", "lane": "left"}
    event = SpawnEvent.from_dict(data)
    
    assert event.t == 20.0
    assert event.enemy_type == "ogre_king"
    assert event.count == 1
    assert event.spacing == 0.0
    assert event.lane == "left"


def test_spawn_event_default_lane():
    """Test that lane defaults to 'default' if not provided."""
    data = {"t": 0.0, "spawn": "grunt"}
    event = SpawnEvent.from_dict(data)
    
    assert event.lane == "default"


def test_wave_scheduler_init():
    """Test WaveScheduler initialization."""
    rng = MockRng(42)
    events = [
        SpawnEvent(t=0.0, enemy_type="grunt", count=5, spacing=0.5, lane="center")
    ]
    
    scheduler = WaveScheduler(events, rng)
    
    assert len(scheduler.events) == 1
    assert scheduler.next_index == 0
    assert scheduler.elapsed == 0.0


def test_wave_scheduler_sorts_events():
    """Test that WaveScheduler sorts events by time."""
    rng = MockRng(42)
    events = [
        SpawnEvent(t=10.0, enemy_type="runner", count=1, spacing=0.0, lane="center"),
        SpawnEvent(t=0.0, enemy_type="grunt", count=1, spacing=0.0, lane="center"),
        SpawnEvent(t=5.0, enemy_type="soldier", count=1, spacing=0.0, lane="center"),
    ]
    
    scheduler = WaveScheduler(events, rng)
    
    assert scheduler.events[0].t == 0.0
    assert scheduler.events[1].t == 5.0
    assert scheduler.events[2].t == 10.0


def test_wave_scheduler_load_from_json():
    """Test loading wave schedule from JSON file."""
    rng = MockRng(42)
    
    wave_data = [
        {"t": 0.0, "spawn": "grunt", "count": 6, "spacing": 0.4, "lane": "center"},
        {"t": 8.0, "spawn": "runner", "count": 10, "spacing": 0.2, "lane": "left"},
        {"t": 20.0, "boss": "ogre_king", "lane": "center"}
    ]
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(wave_data, f)
        temp_path = f.name
    
    try:
        scheduler = WaveScheduler.load_from_json(temp_path, rng)
        
        assert len(scheduler.events) == 3
        assert scheduler.events[0].enemy_type == "grunt"
        assert scheduler.events[0].count == 6
        assert scheduler.events[1].enemy_type == "runner"
        assert scheduler.events[2].enemy_type == "ogre_king"
        assert scheduler.events[2].count == 1  # Boss should have count=1
    finally:
        Path(temp_path).unlink()


def test_wave_scheduler_spawn_timing():
    """Test that spawns occur at correct times."""
    rng = MockRng(42)
    events = [
        SpawnEvent(t=0.0, enemy_type="grunt", count=3, spacing=1.0, lane="center")
    ]
    
    scheduler = WaveScheduler(events, rng)
    spawned = []
    
    def on_spawn(payload):
        spawned.append(payload)
    
    scheduler.start(seed=42, on_spawn=on_spawn)
    
    # Update just before first spawn
    scheduler.update(0.5)
    assert len(spawned) == 1  # First spawn at t=0.0
    
    # Update to trigger second spawn
    scheduler.update(0.6)  # Total elapsed = 1.1
    assert len(spawned) == 2  # Second spawn at t=1.0
    
    # Update to trigger third spawn
    scheduler.update(1.0)  # Total elapsed = 2.1
    assert len(spawned) == 3  # Third spawn at t=2.0


def test_wave_scheduler_multiple_events():
    """Test scheduler with multiple spawn events."""
    rng = MockRng(42)
    events = [
        SpawnEvent(t=0.0, enemy_type="grunt", count=2, spacing=0.5, lane="center"),
        SpawnEvent(t=5.0, enemy_type="runner", count=2, spacing=0.5, lane="left"),
    ]
    
    scheduler = WaveScheduler(events, rng)
    spawned = []
    
    scheduler.start(seed=42, on_spawn=lambda p: spawned.append(p))
    
    # Trigger first event
    scheduler.update(1.0)
    assert len(spawned) == 2
    assert spawned[0]["data"]["type"] == "grunt"
    assert spawned[1]["data"]["type"] == "grunt"
    
    # Trigger second event
    scheduler.update(5.0)  # Total elapsed = 6.0
    assert len(spawned) == 4
    assert spawned[2]["data"]["type"] == "runner"
    assert spawned[3]["data"]["type"] == "runner"


def test_wave_scheduler_event_payload_format():
    """Test that spawn event payloads have correct versioned format."""
    rng = MockRng(42)
    events = [
        SpawnEvent(t=0.0, enemy_type="grunt", count=1, spacing=0.0, lane="center")
    ]
    
    scheduler = WaveScheduler(events, rng)
    spawned = []
    
    scheduler.start(seed=42, on_spawn=lambda p: spawned.append(p))
    scheduler.update(0.1)
    
    assert len(spawned) == 1
    payload = spawned[0]
    
    # Check required fields
    assert payload["topic"] == "wave.spawn.v1"
    assert payload["version"] == "1.0.0"
    assert "timestamp" in payload
    assert "seed" in payload
    
    # Check data fields
    data = payload["data"]
    assert data["type"] == "grunt"
    assert data["lane"] == "center"
    assert "spawn_id" in data
    assert "event_index" in data


def test_wave_scheduler_deterministic_with_same_seed():
    """Test that scheduler produces identical results with same seed."""
    wave_data = [
        SpawnEvent(t=0.0, enemy_type="grunt", count=5, spacing=0.2, lane="center")
    ]
    
    # Run 1
    rng1 = MockRng(42)
    scheduler1 = WaveScheduler(wave_data.copy(), rng1)
    spawned1 = []
    scheduler1.start(seed=42, on_spawn=lambda p: spawned1.append(p))
    scheduler1.update(2.0)
    
    # Run 2 with same seed
    rng2 = MockRng(42)
    scheduler2 = WaveScheduler(wave_data.copy(), rng2)
    spawned2 = []
    scheduler2.start(seed=42, on_spawn=lambda p: spawned2.append(p))
    scheduler2.update(2.0)
    
    # Should produce same number of spawns
    assert len(spawned1) == len(spawned2)
    
    # Seeds should match
    for p1, p2 in zip(spawned1, spawned2):
        assert p1["seed"] == p2["seed"]


def test_wave_scheduler_is_complete():
    """Test is_complete property."""
    rng = MockRng(42)
    events = [
        SpawnEvent(t=0.0, enemy_type="grunt", count=2, spacing=0.5, lane="center")
    ]
    
    scheduler = WaveScheduler(events, rng)
    spawned = []
    scheduler.start(seed=42, on_spawn=lambda p: spawned.append(p))
    
    assert not scheduler.is_complete
    
    # Complete all spawns
    scheduler.update(2.0)
    
    assert scheduler.is_complete


def test_wave_scheduler_progress():
    """Test progress property."""
    rng = MockRng(42)
    events = [
        SpawnEvent(t=0.0, enemy_type="grunt", count=1, spacing=0.0, lane="center"),
        SpawnEvent(t=5.0, enemy_type="runner", count=1, spacing=0.0, lane="center"),
    ]
    
    scheduler = WaveScheduler(events, rng)
    spawned = []
    scheduler.start(seed=42, on_spawn=lambda p: spawned.append(p))
    
    assert scheduler.progress == 0.0
    
    scheduler.update(1.0)
    assert scheduler.progress == 0.5
    
    scheduler.update(5.0)
    assert scheduler.progress == 1.0


def test_wave_scheduler_no_callback():
    """Test that scheduler doesn't crash if no callback is set."""
    rng = MockRng(42)
    events = [
        SpawnEvent(t=0.0, enemy_type="grunt", count=1, spacing=0.0, lane="center")
    ]
    
    scheduler = WaveScheduler(events, rng)
    # Don't call start() to set callback
    
    # Should not crash
    scheduler.update(1.0)


def test_wave_scheduler_spawn_id_increments():
    """Test that spawn IDs increment across events."""
    rng = MockRng(42)
    events = [
        SpawnEvent(t=0.0, enemy_type="grunt", count=2, spacing=0.5, lane="center")
    ]
    
    scheduler = WaveScheduler(events, rng)
    spawned = []
    scheduler.start(seed=42, on_spawn=lambda p: spawned.append(p))
    
    scheduler.update(2.0)
    
    assert spawned[0]["data"]["spawn_id"] == "S1"
    assert spawned[1]["data"]["spawn_id"] == "S2"


def test_wave_scheduler_empty_schedule():
    """Test scheduler with empty event list."""
    rng = MockRng(42)
    scheduler = WaveScheduler([], rng)
    
    spawned = []
    scheduler.start(seed=42, on_spawn=lambda p: spawned.append(p))
    
    scheduler.update(10.0)
    
    assert len(spawned) == 0
    assert scheduler.is_complete
    assert scheduler.progress == 1.0
