"""Tests for spatial.py module."""

import pytest
from td_engine.spatial import NaiveSpatialIndex
from td_engine.enemy import Enemy
from td_engine.core import Vec2
from td_engine.path import Path


def test_spatial_query_circle_finds_in_range():
    """Test that query_circle finds entities within radius."""
    enemies = [
        Enemy(pos=Vec2(0, 0), hp=100, speed=5, path=Path([Vec2(0, 0)])),
        Enemy(pos=Vec2(5, 0), hp=100, speed=5, path=Path([Vec2(5, 0)])),
        Enemy(pos=Vec2(10, 0), hp=100, speed=5, path=Path([Vec2(10, 0)])),
    ]
    
    index = NaiveSpatialIndex(enemies)
    results = list(index.query_circle(Vec2(0, 0), radius=6))
    
    # Should find first two enemies (at 0 and 5 units)
    assert len(results) == 2
    assert enemies[0] in results
    assert enemies[1] in results


def test_spatial_query_circle_excludes_out_of_range():
    """Test that query_circle excludes entities outside radius."""
    enemies = [
        Enemy(pos=Vec2(0, 0), hp=100, speed=5, path=Path([Vec2(0, 0)])),
        Enemy(pos=Vec2(20, 0), hp=100, speed=5, path=Path([Vec2(20, 0)])),
    ]
    
    index = NaiveSpatialIndex(enemies)
    results = list(index.query_circle(Vec2(0, 0), radius=5))
    
    # Should only find first enemy
    assert len(results) == 1
    assert enemies[0] in results


def test_spatial_query_circle_excludes_dead():
    """Test that query_circle excludes dead entities."""
    enemies = [
        Enemy(pos=Vec2(0, 0), hp=100, speed=5, path=Path([Vec2(0, 0)])),
        Enemy(pos=Vec2(1, 0), hp=10, speed=5, path=Path([Vec2(1, 0)])),
    ]
    
    # Kill second enemy
    enemies[1].apply_damage(20)
    
    index = NaiveSpatialIndex(enemies)
    results = list(index.query_circle(Vec2(0, 0), radius=5))
    
    # Should only find alive enemy
    assert len(results) == 1
    assert enemies[0] in results


def test_spatial_query_circle_empty():
    """Test query_circle with no entities."""
    index = NaiveSpatialIndex([])
    results = list(index.query_circle(Vec2(0, 0), radius=10))
    
    assert len(results) == 0


def test_spatial_query_circle_exact_radius():
    """Test query_circle with entity exactly at radius."""
    enemies = [
        Enemy(pos=Vec2(3, 4), hp=100, speed=5, path=Path([Vec2(3, 4)])),  # Distance = 5
    ]
    
    index = NaiveSpatialIndex(enemies)
    
    # Should include entity at exactly radius distance
    results = list(index.query_circle(Vec2(0, 0), radius=5.0))
    assert len(results) == 1
    
    # Should exclude if just under radius
    results = list(index.query_circle(Vec2(0, 0), radius=4.9))
    assert len(results) == 0
