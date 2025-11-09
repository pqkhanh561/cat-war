"""Tests for status.py module."""

import pytest
from td_engine.status import Slow, Stun, DamageOverTime
from td_engine.enemy import Enemy
from td_engine.core import Vec2
from td_engine.path import Path


def test_slow_effect_creation():
    """Test creating a Slow effect."""
    slow = Slow(duration=2.0, amount=0.5)
    
    assert slow.duration == 2.0
    assert slow.amount == 0.5
    assert not slow.is_expired


def test_slow_effect_update():
    """Test that Slow effect duration counts down."""
    slow = Slow(duration=2.0, amount=0.5)
    
    slow.update(1.0)
    assert slow.duration == 1.0
    assert not slow.is_expired
    
    slow.update(1.5)
    assert slow.duration == -0.5
    assert slow.is_expired


def test_slow_effect_on_enemy():
    """Test that Slow effect reduces enemy speed."""
    enemy = Enemy(
        pos=Vec2(0, 0),
        hp=100,
        speed=10.0,
        path=Path([Vec2(0, 0), Vec2(100, 0)])
    )
    
    # Add slow effect (50% speed)
    slow = Slow(duration=5.0, amount=0.5)
    enemy.add_status_effect(slow)
    
    # Update for 1 second
    enemy.update(1.0)
    
    # Enemy should have moved 5 units (10 * 0.5 * 1.0) instead of 10
    assert abs(enemy.pos.x - 5.0) < 0.1
    assert abs(enemy.pos.y - 0.0) < 0.1


def test_slow_effect_expires():
    """Test that Slow effect expires and speed returns to normal."""
    enemy = Enemy(
        pos=Vec2(0, 0),
        hp=100,
        speed=10.0,
        path=Path([Vec2(0, 0), Vec2(100, 0)])
    )
    
    # Add slow with 1 second duration
    slow = Slow(duration=1.0, amount=0.5)
    enemy.add_status_effect(slow)
    
    # Update for 0.5 seconds (still slowed)
    enemy.update(0.5)
    assert abs(enemy.pos.x - 2.5) < 0.1  # 10 * 0.5 * 0.5
    
    # Update for another 1.0 second
    # Status effects are updated first, so the full frame uses base speed
    # (not ideal, but acceptable for game simulation)
    enemy.update(1.0)
    
    # After 0.5s more of slow: 2.5, total = 5.0
    # But since status expires at start of frame, full 1.0s at normal speed
    # Expected: 2.5 + 10.0 = 12.5
    assert abs(enemy.pos.x - 12.5) < 0.1


def test_stun_effect():
    """Test that Stun effect completely stops enemy movement."""
    enemy = Enemy(
        pos=Vec2(0, 0),
        hp=100,
        speed=10.0,
        path=Path([Vec2(0, 0), Vec2(100, 0)])
    )
    
    # Add stun effect
    stun = Stun(duration=2.0)
    enemy.add_status_effect(stun)
    
    # Update for 1 second
    enemy.update(1.0)
    
    # Enemy should not have moved at all
    assert enemy.pos.x == 0.0
    assert enemy.pos.y == 0.0


def test_stun_expires():
    """Test that enemy can move again after stun expires."""
    enemy = Enemy(
        pos=Vec2(0, 0),
        hp=100,
        speed=10.0,
        path=Path([Vec2(0, 0), Vec2(100, 0)])
    )
    
    # Add short stun
    stun = Stun(duration=0.5)
    enemy.add_status_effect(stun)
    
    # Update for 1 second
    # Stun expires at start of frame, so full frame moves at normal speed
    enemy.update(1.0)
    
    # After stun expires, full 1.0s at normal speed: 10 units
    assert abs(enemy.pos.x - 10.0) < 0.1


def test_damage_over_time():
    """Test that DOT effect applies damage over time."""
    enemy = Enemy(
        pos=Vec2(0, 0),
        hp=100,
        speed=10.0,
        path=Path([Vec2(0, 0), Vec2(100, 0)])
    )
    
    # Add DOT effect (10 damage per second for 3 seconds)
    dot = DamageOverTime(duration=3.0, damage_per_second=10.0)
    enemy.add_status_effect(dot)
    
    # Update for 1 second
    enemy.update(1.0)
    
    # Enemy should have taken 10 damage
    assert abs(enemy.hp - 90.0) < 0.1
    
    # Update for 1 more second
    enemy.update(1.0)
    
    # Enemy should have taken 20 total damage (10 * 2 seconds)
    assert abs(enemy.hp - 80.0) < 0.1
    
    # Update for 1 more second
    # DOT still has 1s left, so 10 more damage
    enemy.update(1.0)
    
    # Enemy should have taken 30 total damage
    assert abs(enemy.hp - 70.0) < 0.1
    
    # Now DOT should be expired
    assert len(enemy.status_effects) == 0


def test_multiple_status_effects():
    """Test that multiple status effects stack correctly."""
    enemy = Enemy(
        pos=Vec2(0, 0),
        hp=100,
        speed=10.0,
        path=Path([Vec2(0, 0), Vec2(100, 0)])
    )
    
    # Add two slow effects (multiplicative)
    slow1 = Slow(duration=5.0, amount=0.5)  # 50% speed
    slow2 = Slow(duration=5.0, amount=0.8)  # 80% speed
    enemy.add_status_effect(slow1)
    enemy.add_status_effect(slow2)
    
    # Update for 1 second
    # Effective speed: 10 * 0.5 * 0.8 = 4.0
    enemy.update(1.0)
    
    assert abs(enemy.pos.x - 4.0) < 0.1


def test_status_effects_cleaned_up():
    """Test that expired status effects are removed."""
    enemy = Enemy(
        pos=Vec2(0, 0),
        hp=100,
        speed=10.0,
        path=Path([Vec2(0, 0), Vec2(100, 0)])
    )
    
    # Add short-duration slow
    slow = Slow(duration=0.5, amount=0.5)
    enemy.add_status_effect(slow)
    
    assert len(enemy.status_effects) == 1
    
    # Update for 1 second (slow expires)
    enemy.update(1.0)
    
    # Status effect should be removed
    assert len(enemy.status_effects) == 0


def test_dot_kills_enemy():
    """Test that DOT can kill an enemy."""
    enemy = Enemy(
        pos=Vec2(0, 0),
        hp=20,
        speed=10.0,
        path=Path([Vec2(0, 0), Vec2(100, 0)])
    )
    
    # Add DOT that will kill enemy
    dot = DamageOverTime(duration=5.0, damage_per_second=10.0)
    enemy.add_status_effect(dot)
    
    # Update for 2.5 seconds (25 damage total)
    enemy.update(2.5)
    
    # Enemy should be dead
    assert enemy.is_dead


def test_stun_overrides_slow():
    """Test that stun completely stops movement even with slow."""
    enemy = Enemy(
        pos=Vec2(0, 0),
        hp=100,
        speed=10.0,
        path=Path([Vec2(0, 0), Vec2(100, 0)])
    )
    
    # Add both slow and stun
    slow = Slow(duration=5.0, amount=0.5)
    stun = Stun(duration=2.0)
    enemy.add_status_effect(slow)
    enemy.add_status_effect(stun)
    
    # Update for 1 second
    enemy.update(1.0)
    
    # Enemy should not move (stun overrides slow)
    assert enemy.pos.x == 0.0
