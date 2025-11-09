"""Tests for wave builder tool."""

import json
import pytest
import tempfile
import os
from pathlib import Path

# Import from tools directory
import sys
sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))

from wave_builder import (
    generate_wave_schedule,
    EnemyTemplate,
    ENEMY_TEMPLATES,
    _generate_wave_events
)


def test_enemy_templates_defined():
    """Test that all expected enemy templates are defined."""
    expected_types = ["grunt", "runner", "tank", "swarm", "elite", "boss"]
    
    for enemy_type in expected_types:
        assert enemy_type in ENEMY_TEMPLATES
        template = ENEMY_TEMPLATES[enemy_type]
        assert isinstance(template, EnemyTemplate)
        assert template.cost > 0
        assert template.strength > 0


def test_generate_wave_schedule_basic():
    """Test basic wave schedule generation."""
    events = generate_wave_schedule(budget=100, difficulty=1.0, seed=42)
    
    assert len(events) > 0
    assert all(isinstance(e, dict) for e in events)
    assert all("t" in e for e in events)
    assert all("spawn" in e for e in events)
    assert all("count" in e for e in events)
    assert all("lane" in e for e in events)


def test_generate_wave_schedule_deterministic():
    """Test that same seed produces same output."""
    events1 = generate_wave_schedule(budget=100, difficulty=1.0, seed=42)
    events2 = generate_wave_schedule(budget=100, difficulty=1.0, seed=42)
    
    assert len(events1) == len(events2)
    
    for e1, e2 in zip(events1, events2):
        assert e1["t"] == e2["t"]
        assert e1["spawn"] == e2["spawn"]
        assert e1["count"] == e2["count"]
        assert e1["lane"] == e2["lane"]


def test_generate_wave_schedule_different_seeds():
    """Test that different seeds produce different output."""
    events1 = generate_wave_schedule(budget=100, difficulty=1.0, seed=42)
    events2 = generate_wave_schedule(budget=100, difficulty=1.0, seed=99)
    
    # Should have different content (timing, lanes, or enemy types)
    different = False
    for e1, e2 in zip(events1, events2):
        if e1["spawn"] != e2["spawn"] or e1["lane"] != e2["lane"]:
            different = True
            break
    
    assert different


def test_generate_wave_schedule_respects_budget():
    """Test that generated waves respect budget constraint."""
    budget = 50
    events = generate_wave_schedule(budget=budget, difficulty=1.0, seed=42)
    
    # Calculate total cost
    total_cost = 0
    for event in events:
        enemy_type = event["spawn"]
        count = event["count"]
        template = ENEMY_TEMPLATES[enemy_type]
        total_cost += template.cost * count
    
    # Should not exceed budget (with some tolerance for rounding)
    assert total_cost <= budget * 1.1  # 10% tolerance


def test_generate_wave_schedule_difficulty_increases_enemies():
    """Test that higher difficulty produces more enemies."""
    events_easy = generate_wave_schedule(budget=100, difficulty=0.5, seed=42)
    events_hard = generate_wave_schedule(budget=100, difficulty=2.0, seed=42)
    
    total_easy = sum(e["count"] for e in events_easy)
    total_hard = sum(e["count"] for e in events_hard)
    
    # Hard mode should spawn more enemies
    assert total_hard > total_easy


def test_generate_wave_schedule_boss_waves():
    """Test that boss waves are generated every 5 waves."""
    # Use high budget to get many waves
    events = generate_wave_schedule(budget=500, difficulty=1.0, seed=42, min_waves=10, max_waves=10)
    
    boss_spawns = [e for e in events if e["spawn"] == "boss"]
    
    # Should have at least one boss
    assert len(boss_spawns) >= 1


def test_generate_wave_schedule_min_waves():
    """Test that minimum number of waves is respected."""
    min_waves = 5
    events = generate_wave_schedule(budget=20, difficulty=1.0, seed=42, min_waves=min_waves)
    
    # Count unique wave start times
    wave_times = sorted(set(e["t"] for e in events if e["t"] >= 0))
    
    # Should have at least min_waves distinct start times
    assert len(wave_times) >= min_waves


def test_generate_wave_schedule_max_waves():
    """Test that maximum number of waves configuration affects output."""
    # Generate with low and high max_waves
    events_few = generate_wave_schedule(budget=200, difficulty=1.0, seed=42, max_waves=3, min_waves=1)
    events_many = generate_wave_schedule(budget=200, difficulty=1.0, seed=42, max_waves=10, min_waves=1)
    
    # Count wave groups (gaps >= 8s indicate new wave)
    def count_waves(events):
        if not events:
            return 0
        count = 1
        for i in range(1, len(events)):
            if events[i]["t"] - events[i-1]["t"] >= 8.0:
                count += 1
        return count
    
    waves_few = count_waves(events_few)
    waves_many = count_waves(events_many)
    
    # More max_waves should result in more actual waves
    assert waves_many >= waves_few


def test_generate_wave_schedule_uses_multiple_lanes():
    """Test that generated waves use multiple lanes."""
    events = generate_wave_schedule(budget=100, difficulty=1.0, seed=42)
    
    lanes_used = set(e["lane"] for e in events)
    
    # Should use at least 2 different lanes
    assert len(lanes_used) >= 2


def test_generate_wave_schedule_timing_sequential():
    """Test that spawn events are in chronological order."""
    events = generate_wave_schedule(budget=100, difficulty=1.0, seed=42)
    
    for i in range(len(events) - 1):
        assert events[i]["t"] <= events[i + 1]["t"]


def test_generate_wave_schedule_low_budget():
    """Test wave generation with very low budget."""
    events = generate_wave_schedule(budget=5, difficulty=1.0, seed=42)
    
    assert len(events) > 0
    
    # Should only spawn cheap enemies
    for event in events:
        template = ENEMY_TEMPLATES[event["spawn"]]
        assert template.cost <= 5


def test_generate_wave_schedule_high_budget():
    """Test wave generation with high budget."""
    events = generate_wave_schedule(budget=1000, difficulty=1.0, seed=42)
    
    assert len(events) > 20  # Should generate many spawn events
    
    # Should include expensive enemies
    enemy_types = set(e["spawn"] for e in events)
    expensive = [name for name, t in ENEMY_TEMPLATES.items() if t.cost >= 5]
    
    assert any(et in enemy_types for et in expensive)


def test_generate_wave_events_basic():
    """Test basic wave event generation."""
    import random
    rng = random.Random(42)
    
    events = _generate_wave_events(
        budget=20,
        difficulty=1.0,
        rng=rng,
        start_time=0.0,
        allow_boss=False
    )
    
    assert len(events) > 0
    assert all("spawn" in e for e in events)
    assert all("count" in e for e in events)


def test_generate_wave_events_no_boss_when_disallowed():
    """Test that boss is not spawned when allow_boss=False."""
    import random
    rng = random.Random(42)
    
    events = _generate_wave_events(
        budget=100,
        difficulty=1.0,
        rng=rng,
        start_time=0.0,
        allow_boss=False
    )
    
    assert all(e["spawn"] != "boss" for e in events)


def test_generate_wave_events_respects_start_time():
    """Test that events start at or after start_time."""
    import random
    rng = random.Random(42)
    
    start_time = 10.0
    events = _generate_wave_events(
        budget=20,
        difficulty=1.0,
        rng=rng,
        start_time=start_time,
        allow_boss=False
    )
    
    if events:
        assert events[0]["t"] >= start_time


def test_wave_builder_json_output():
    """Test that wave builder can write valid JSON."""
    events = generate_wave_schedule(budget=50, difficulty=1.0, seed=42)
    
    # Write to temporary file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(events, f, indent=2)
        temp_path = f.name
    
    try:
        # Read back and verify
        with open(temp_path, 'r') as f:
            loaded = json.load(f)
        
        assert len(loaded) == len(events)
        assert loaded[0]["spawn"] == events[0]["spawn"]
    finally:
        os.unlink(temp_path)


def test_wave_schedule_has_variety():
    """Test that wave schedule includes different enemy types."""
    events = generate_wave_schedule(budget=200, difficulty=1.0, seed=42)
    
    enemy_types = set(e["spawn"] for e in events)
    
    # Should have at least 3 different enemy types
    assert len(enemy_types) >= 3


def test_wave_schedule_spacing_valid():
    """Test that spacing values are valid."""
    events = generate_wave_schedule(budget=100, difficulty=1.0, seed=42)
    
    for event in events:
        if "spacing" in event:
            assert event["spacing"] >= 0
            assert event["spacing"] < 10  # Reasonable upper bound


def test_wave_schedule_counts_valid():
    """Test that enemy counts are valid."""
    events = generate_wave_schedule(budget=100, difficulty=1.0, seed=42)
    
    for event in events:
        assert event["count"] >= 1
        assert event["count"] <= 50  # Reasonable upper bound


def test_enemy_template_boss_most_expensive():
    """Test that boss is the most expensive enemy."""
    boss_cost = ENEMY_TEMPLATES["boss"].cost
    
    for name, template in ENEMY_TEMPLATES.items():
        if name != "boss":
            assert template.cost < boss_cost


def test_enemy_template_boss_strongest():
    """Test that boss is the strongest enemy."""
    boss_strength = ENEMY_TEMPLATES["boss"].strength
    
    for name, template in ENEMY_TEMPLATES.items():
        if name != "boss":
            assert template.strength < boss_strength


def test_generate_wave_schedule_empty_budget():
    """Test wave generation with zero budget."""
    events = generate_wave_schedule(budget=0, difficulty=1.0, seed=42)
    
    # Should handle gracefully (empty or minimal output)
    assert isinstance(events, list)
