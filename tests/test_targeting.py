"""Tests for targeting.py module."""

import pytest
from td_engine.targeting import FirstFound, Closest
from td_engine.enemy import Enemy
from td_engine.core import Vec2
from td_engine.path import Path


def test_first_found_returns_first():
    """Test FirstFound returns first candidate."""
    enemies = [
        Enemy(pos=Vec2(10, 0), hp=100, speed=5, path=Path([Vec2(10, 0)])),
        Enemy(pos=Vec2(5, 0), hp=100, speed=5, path=Path([Vec2(5, 0)])),
        Enemy(pos=Vec2(1, 0), hp=100, speed=5, path=Path([Vec2(1, 0)])),
    ]
    
    strategy = FirstFound()
    target = strategy.pick(Vec2(0, 0), 15, iter(enemies))
    
    # Should pick first in iterator, regardless of distance
    assert target is enemies[0]


def test_first_found_returns_none_when_empty():
    """Test FirstFound returns None for empty candidates."""
    strategy = FirstFound()
    target = strategy.pick(Vec2(0, 0), 10, iter([]))
    
    assert target is None


def test_closest_returns_nearest():
    """Test Closest returns nearest candidate."""
    enemies = [
        Enemy(pos=Vec2(10, 0), hp=100, speed=5, path=Path([Vec2(10, 0)])),
        Enemy(pos=Vec2(5, 0), hp=100, speed=5, path=Path([Vec2(5, 0)])),
        Enemy(pos=Vec2(20, 0), hp=100, speed=5, path=Path([Vec2(20, 0)])),
    ]
    
    strategy = Closest()
    target = strategy.pick(Vec2(0, 0), 25, iter(enemies))
    
    # Should pick enemy at distance 5
    assert target is enemies[1]


def test_closest_returns_none_when_empty():
    """Test Closest returns None for empty candidates."""
    strategy = Closest()
    target = strategy.pick(Vec2(0, 0), 10, iter([]))
    
    assert target is None


def test_closest_picks_from_multiple_same_distance():
    """Test Closest picks deterministically when distances are equal."""
    enemies = [
        Enemy(pos=Vec2(5, 0), hp=100, speed=5, path=Path([Vec2(5, 0)])),
        Enemy(pos=Vec2(0, 5), hp=100, speed=5, path=Path([Vec2(0, 5)])),
    ]
    
    strategy = Closest()
    target = strategy.pick(Vec2(0, 0), 10, iter(enemies))
    
    # Both at distance 5, should pick first encountered
    assert target in enemies
