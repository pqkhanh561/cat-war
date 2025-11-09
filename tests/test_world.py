"""Tests for world.py module."""

import pytest
from td_engine.world import GameModel
from td_engine.events import EventBus
from td_engine.enemy import Enemy
from td_engine.core import Vec2
from td_engine.path import Path


class FakeSpatialIndex:
    """Fake spatial index for testing."""
    def rebuild(self, targets):
        pass


class FakeTower:
    """Fake tower for testing."""
    def __init__(self):
        self.update_count = 0
        self.space = FakeSpatialIndex()
    
    def update(self, dt):
        self.update_count += 1


class FakeDynamic:
    """Fake dynamic for testing."""
    def __init__(self, done_after=3):
        self.update_count = 0
        self.done_after = done_after
    
    def update(self, dt):
        self.update_count += 1
    
    @property
    def done(self):
        return self.update_count >= self.done_after


def test_world_creation():
    """Test that world can be created with event bus."""
    bus = EventBus()
    world = GameModel(bus)
    
    assert world.bus is bus
    assert len(world.enemies) == 0
    assert len(world.towers) == 0
    assert len(world.dynamics) == 0


def test_world_update_calls_entity_updates():
    """Test that world.update() calls update on all entities."""
    bus = EventBus()
    world = GameModel(bus)
    
    enemy = Enemy(pos=Vec2(0, 0), hp=100, speed=5, path=Path([Vec2(0, 0), Vec2(10, 0)]))
    tower = FakeTower()
    dynamic = FakeDynamic()
    
    world.enemies.append(enemy)
    world.towers.append(tower)
    world.dynamics.append(dynamic)
    
    world.update(0.1)
    
    assert tower.update_count == 1
    assert dynamic.update_count == 1


def test_world_cleanup_dead_enemies():
    """Test that dead enemies are removed after update."""
    bus = EventBus()
    world = GameModel(bus)
    
    alive_enemy = Enemy(pos=Vec2(0, 0), hp=100, speed=5, path=Path([Vec2(0, 0)]))
    dead_enemy = Enemy(pos=Vec2(5, 5), hp=10, speed=5, path=Path([Vec2(5, 5)]))
    
    world.enemies.append(alive_enemy)
    world.enemies.append(dead_enemy)
    
    # Kill one enemy
    dead_enemy.apply_damage(20)
    
    world.update(0.1)
    
    # Dead enemy should be removed
    assert len(world.enemies) == 1
    assert world.enemies[0] is alive_enemy


def test_world_cleanup_done_dynamics():
    """Test that done dynamics are removed after update."""
    bus = EventBus()
    world = GameModel(bus)
    
    dynamic1 = FakeDynamic(done_after=2)
    dynamic2 = FakeDynamic(done_after=5)
    
    world.add_dynamic(dynamic1)
    world.add_dynamic(dynamic2)
    
    # Update 3 times - dynamic1 should be done
    for _ in range(3):
        world.update(0.1)
    
    # dynamic1 should be removed
    assert len(world.dynamics) == 1
    assert world.dynamics[0] is dynamic2


def test_world_add_dynamic():
    """Test adding dynamics to the world."""
    bus = EventBus()
    world = GameModel(bus)
    
    dynamic = FakeDynamic()
    world.add_dynamic(dynamic)
    
    assert len(world.dynamics) == 1
    assert world.dynamics[0] is dynamic
