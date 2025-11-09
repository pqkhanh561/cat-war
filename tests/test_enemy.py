"""Tests for enemy.py module."""

import pytest
from td_engine.enemy import Enemy
from td_engine.core import Vec2
from td_engine.path import Path


def test_enemy_movement():
    """Test that enemy moves along waypoints."""
    path = Path([Vec2(0, 0), Vec2(10, 0), Vec2(10, 10)])
    enemy = Enemy(pos=Vec2(0, 0), hp=100, speed=5, path=path)
    
    # Should be targeting first waypoint
    assert enemy.waypoint == 0
    
    # Move for 2 seconds at speed 5 = 10 units
    enemy.update(2.0)
    
    # Should have reached waypoint 0 and 1, now targeting waypoint 2
    assert enemy.waypoint == 2
    assert enemy.pos.x == 10
    assert enemy.pos.y == 0


def test_enemy_partial_movement():
    """Test enemy moves partway to waypoint."""
    path = Path([Vec2(0, 0), Vec2(10, 0)])
    enemy = Enemy(pos=Vec2(0, 0), hp=100, speed=5, path=path)
    
    # Move for 1 second = 5 units
    enemy.update(1.0)
    
    # Should skip waypoint 0 (already there), move halfway to waypoint 1
    assert enemy.waypoint == 1  # Targeting waypoint 1
    assert abs(enemy.pos.x - 5.0) < 0.1
    assert abs(enemy.pos.y) < 0.1


def test_enemy_damage():
    """Test enemy takes damage correctly."""
    enemy = Enemy(pos=Vec2(0, 0), hp=100, speed=5, path=Path([Vec2(0, 0)]))
    
    assert not enemy.is_dead
    
    enemy.apply_damage(30)
    assert enemy.hp == 70
    assert not enemy.is_dead
    
    enemy.apply_damage(80)
    assert enemy.hp == -10
    assert enemy.is_dead


def test_enemy_death_callback():
    """Test that on_death is called when enemy dies."""
    died = []
    
    def handle_death(e):
        died.append(e)
    
    enemy = Enemy(
        pos=Vec2(0, 0),
        hp=50,
        speed=5,
        path=Path([Vec2(0, 0)]),
        on_death=handle_death
    )
    
    enemy.apply_damage(60)
    
    assert enemy.is_dead
    assert len(died) == 1
    assert died[0] is enemy


def test_enemy_no_movement_when_dead():
    """Test that dead enemies don't move."""
    path = Path([Vec2(0, 0), Vec2(10, 0)])
    enemy = Enemy(pos=Vec2(0, 0), hp=10, speed=5, path=path)
    
    enemy.apply_damage(20)
    assert enemy.is_dead
    
    original_pos = Vec2(enemy.pos.x, enemy.pos.y)
    enemy.update(1.0)
    
    # Position should not change
    assert enemy.pos.x == original_pos.x
    assert enemy.pos.y == original_pos.y


def test_enemy_reached_end():
    """Test enemy reaching end of path."""
    path = Path([Vec2(0, 0), Vec2(5, 0)])
    enemy = Enemy(pos=Vec2(0, 0), hp=100, speed=10, path=path)
    
    assert not enemy.reached_end()
    
    enemy.update(1.0)  # Move 10 units, reach end
    
    assert enemy.reached_end()
