"""Tests for tower.py module."""

import pytest
from td_engine.tower import Tower
from td_engine.core import Vec2
from td_engine.path import Path
from td_engine.enemy import Enemy


class FakeTargeter:
    """Fake targeter for testing."""
    def __init__(self, target=None):
        self.target = target
    
    def pick(self, origin, radius, candidates):
        # Consume iterator
        list(candidates)
        return self.target


class FakeSpatialIndex:
    """Fake spatial index for testing."""
    def __init__(self, results=None):
        self.results = results or []
        self.query_count = 0
    
    def query_circle(self, center, radius):
        self.query_count += 1
        return iter(self.results)


class FakeProjectileFactory:
    """Fake projectile factory for testing."""
    def __init__(self):
        self.spawn_calls = []
    
    def spawn(self, origin, target, damage, **kwargs):
        self.spawn_calls.append((origin, target, damage))


def test_tower_cooldown():
    """Test that tower respects fire rate cooldown."""
    enemy = Enemy(pos=Vec2(10, 0), hp=100, speed=5, path=Path([Vec2(10, 0)]))
    
    targeter = FakeTargeter(target=enemy)
    space = FakeSpatialIndex(results=[enemy])
    factory = FakeProjectileFactory()
    
    tower = Tower(
        pos=Vec2(0, 0),
        range=20,
        fire_rate=2.0,  # 2 shots per second = 0.5s cooldown
        damage=25,
        targeter=targeter,
        space=space,
        projectile_factory=factory
    )
    
    # First update should spawn projectile
    tower.update(0.1)
    assert len(factory.spawn_calls) == 1
    
    # Second update within cooldown should NOT spawn
    tower.update(0.1)
    assert len(factory.spawn_calls) == 1
    
    # After cooldown expires, should spawn again
    tower.update(0.4)  # Total 0.6s > 0.5s cooldown
    assert len(factory.spawn_calls) == 2


def test_tower_no_target():
    """Test tower doesn't spawn projectile when no target."""
    targeter = FakeTargeter(target=None)
    space = FakeSpatialIndex(results=[])
    factory = FakeProjectileFactory()
    
    tower = Tower(
        pos=Vec2(0, 0),
        range=20,
        fire_rate=1.0,
        damage=25,
        targeter=targeter,
        space=space,
        projectile_factory=factory
    )
    
    tower.update(1.0)
    
    # Should not spawn without target
    assert len(factory.spawn_calls) == 0


def test_tower_spawn_parameters():
    """Test tower passes correct parameters to factory."""
    enemy = Enemy(pos=Vec2(10, 0), hp=100, speed=5, path=Path([Vec2(10, 0)]))
    
    targeter = FakeTargeter(target=enemy)
    space = FakeSpatialIndex(results=[enemy])
    factory = FakeProjectileFactory()
    
    tower = Tower(
        pos=Vec2(5, 5),
        range=20,
        fire_rate=1.0,
        damage=30,
        targeter=targeter,
        space=space,
        projectile_factory=factory
    )
    
    tower.update(1.0)
    
    assert len(factory.spawn_calls) == 1
    origin, target, damage = factory.spawn_calls[0]
    assert origin == tower.pos
    assert target is enemy
    assert damage == 30


def test_tower_queries_spatial_index():
    """Test tower queries spatial index correctly."""
    enemy = Enemy(pos=Vec2(10, 0), hp=100, speed=5, path=Path([Vec2(10, 0)]))
    
    targeter = FakeTargeter(target=enemy)
    space = FakeSpatialIndex(results=[enemy])
    factory = FakeProjectileFactory()
    
    tower = Tower(
        pos=Vec2(0, 0),
        range=15,
        fire_rate=1.0,
        damage=25,
        targeter=targeter,
        space=space,
        projectile_factory=factory
    )
    
    tower.update(1.0)
    
    # Should have queried spatial index
    assert space.query_count == 1
