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


def test_slow_minimum_cap():
    """Test that slow effects cannot reduce speed below 10%."""
    slow = Slow(duration=5.0, amount=0.05)  # Try to set 5%
    # Should be capped at 0.1
    assert slow.amount == 0.1


def test_multiple_slows_minimum_cap():
    """Test that multiple slows respect minimum speed cap."""
    enemy = Enemy(
        pos=Vec2(0, 0),
        hp=100,
        speed=10.0,
        path=Path([Vec2(0, 0), Vec2(100, 0)])
    )
    
    # Add multiple very strong slows
    enemy.add_status_effect(Slow(duration=5.0, amount=0.1))
    enemy.add_status_effect(Slow(duration=5.0, amount=0.1))
    enemy.add_status_effect(Slow(duration=5.0, amount=0.1))
    # 0.1 * 0.1 * 0.1 = 0.001, but should be capped at 0.1
    
    enemy.update(1.0)
    
    # Should move at 10% speed: 10 * 0.1 * 1.0 = 1.0
    assert abs(enemy.pos.x - 1.0) < 0.1


def test_stun_stacking_keeps_longest():
    """Test that only the longest stun is kept."""
    from td_engine.status import apply_stacking_rules
    
    stun1 = Stun(duration=2.0)
    stun2 = Stun(duration=5.0)  # Longest
    stun3 = Stun(duration=3.0)
    
    effects = apply_stacking_rules([stun1, stun2, stun3])
    
    # Should only have one stun
    stuns = [e for e in effects if type(e).__name__ == 'Stun']
    assert len(stuns) == 1
    assert stuns[0].duration == 5.0


def test_dot_stacking_maximum_3():
    """Test that only top 3 DOT effects are kept."""
    from td_engine.status import apply_stacking_rules
    
    dot1 = DamageOverTime(duration=5.0, damage_per_second=10.0)
    dot2 = DamageOverTime(duration=5.0, damage_per_second=20.0)  # Strongest
    dot3 = DamageOverTime(duration=5.0, damage_per_second=15.0)
    dot4 = DamageOverTime(duration=5.0, damage_per_second=5.0)   # Weakest
    dot5 = DamageOverTime(duration=5.0, damage_per_second=12.0)
    
    effects = apply_stacking_rules([dot1, dot2, dot3, dot4, dot5])
    
    # Should only have 3 DOTs
    dots = [e for e in effects if type(e).__name__ == 'DamageOverTime']
    assert len(dots) == 3
    
    # Should be the strongest 3
    damages = sorted([d.damage_per_second for d in dots], reverse=True)
    assert damages == [20.0, 15.0, 12.0]


def test_dot_stacking_additive_damage():
    """Test that multiple DOTs apply damage additively."""
    enemy = Enemy(
        pos=Vec2(0, 0),
        hp=100,
        speed=10.0,
        path=Path([Vec2(0, 0), Vec2(100, 0)])
    )
    
    # Add 3 DOT effects
    enemy.add_status_effect(DamageOverTime(duration=5.0, damage_per_second=10.0))
    enemy.add_status_effect(DamageOverTime(duration=5.0, damage_per_second=15.0))
    enemy.add_status_effect(DamageOverTime(duration=5.0, damage_per_second=5.0))
    # Total: 30 dps
    
    enemy.update(1.0)
    
    # Should take 30 damage
    assert abs(enemy.hp - 70.0) < 0.1


def test_mixed_effects_stacking():
    """Test that mixed effect types all work together."""
    from td_engine.status import apply_stacking_rules
    
    slow1 = Slow(duration=5.0, amount=0.5)
    slow2 = Slow(duration=5.0, amount=0.8)
    stun1 = Stun(duration=2.0)
    stun2 = Stun(duration=3.0)
    dot1 = DamageOverTime(duration=5.0, damage_per_second=10.0)
    dot2 = DamageOverTime(duration=5.0, damage_per_second=15.0)
    
    effects = apply_stacking_rules([slow1, slow2, stun1, stun2, dot1, dot2])
    
    # Should have: 2 slows, 1 stun (longest), 2 dots
    slows = [e for e in effects if type(e).__name__ == 'Slow']
    stuns = [e for e in effects if type(e).__name__ == 'Stun']
    dots = [e for e in effects if type(e).__name__ == 'DamageOverTime']
    
    assert len(slows) == 2
    assert len(stuns) == 1
    assert len(dots) == 2
    assert stuns[0].duration == 3.0  # Longest stun


def test_effect_type_property():
    """Test that effects have correct effect_type property."""
    slow = Slow(duration=5.0, amount=0.5)
    stun = Stun(duration=2.0)
    dot = DamageOverTime(duration=5.0, damage_per_second=10.0)
    
    assert slow.effect_type == "slow"
    assert stun.effect_type == "stun"
    assert dot.effect_type == "dot"
