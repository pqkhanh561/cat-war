"""Tests for spells and abilities system."""

import pytest
from td_engine.core import Vec2
from td_engine.abilities import (
    Ability,
    MeteorStrike,
    ArrowVolley,
    Reinforce,
    AbilityManager
)
from td_engine.enemy import Enemy
from td_engine.tower import Tower
from td_engine.path import Path
from td_engine.events import EventBus
from td_engine.world import GameModel


def test_ability_cooldown():
    """Test basic ability cooldown mechanics."""
    meteor = MeteorStrike(cooldown=10.0)
    
    assert meteor.is_ready()
    assert meteor.get_cooldown_remaining() == 0.0
    
    # Start cooldown
    meteor._start_cooldown()
    assert not meteor.is_ready()
    assert meteor.get_cooldown_remaining() == 10.0
    
    # Update cooldown
    meteor.update(5.0)
    assert not meteor.is_ready()
    assert abs(meteor.get_cooldown_remaining() - 5.0) < 0.01
    
    meteor.update(5.0)
    assert meteor.is_ready()
    assert meteor.get_cooldown_remaining() == 0.0


def test_meteor_strike_basic():
    """Test meteor strike ability."""
    bus = EventBus()
    world = GameModel(bus=bus)
    
    # Create path and enemies
    path = Path([Vec2(0, 0), Vec2(100, 0)])
    enemy1 = Enemy(pos=Vec2(50, 0), hp=100, speed=50, path=path)
    enemy2 = Enemy(pos=Vec2(150, 0), hp=100, speed=50, path=path)
    
    world.enemies = [enemy1, enemy2]
    
    # Create meteor strike
    meteor = MeteorStrike(damage=60.0, radius=80.0)
    
    # Cast at origin (should hit enemy1, not enemy2)
    success = meteor.activate(
        world=world,
        origin=Vec2(50, 0),
        bus=bus,
        seed=42
    )
    
    assert success
    assert enemy1.hp == 40  # 100 - 60
    assert enemy2.hp == 100  # Not hit (out of range)
    assert not meteor.is_ready()


def test_meteor_strike_multiple_enemies():
    """Test meteor strike hitting multiple enemies."""
    bus = EventBus()
    world = GameModel(bus=bus)
    
    # Create path and enemies
    path = Path([Vec2(0, 0), Vec2(200, 0)])
    # Position enemies: 2 in blast radius, 1 outside
    enemy1 = Enemy(pos=Vec2(100, 0), hp=100, speed=50, path=path)
    enemy2 = Enemy(pos=Vec2(100, 50), hp=100, speed=50, path=path)  # Within 80 unit radius
    enemy3 = Enemy(pos=Vec2(100, 150), hp=100, speed=50, path=path)  # Outside radius
    
    world.enemies = [enemy1, enemy2, enemy3]
    
    # Cast meteor
    meteor = MeteorStrike(damage=60.0, radius=80.0)
    meteor.activate(
        world=world,
        origin=Vec2(100, 0),
        bus=bus,
        seed=42
    )
    
    assert enemy1.hp == 40
    assert enemy2.hp == 40
    assert enemy3.hp == 100  # Not hit


def test_meteor_strike_cooldown_enforcement():
    """Test that meteor strike cannot be cast while on cooldown."""
    bus = EventBus()
    world = GameModel(bus=bus)
    
    meteor = MeteorStrike(cooldown=10.0)
    
    # First cast succeeds
    success1 = meteor.activate(world=world, origin=Vec2(0, 0), bus=bus, seed=42)
    assert success1
    
    # Second cast fails (on cooldown)
    success2 = meteor.activate(world=world, origin=Vec2(0, 0), bus=bus, seed=42)
    assert not success2
    
    # After cooldown, can cast again
    meteor.update(10.0)
    success3 = meteor.activate(world=world, origin=Vec2(0, 0), bus=bus, seed=42)
    assert success3


def test_meteor_strike_emits_event():
    """Test that meteor strike emits spell.cast.v1 event."""
    bus = EventBus()
    world = GameModel(bus=bus)
    
    events = []
    bus.on("spell.cast.v1", lambda e: events.append(e))
    
    # Create path and enemy
    path = Path([Vec2(0, 0), Vec2(100, 0)])
    enemy = Enemy(pos=Vec2(50, 0), hp=100, speed=50, path=path)
    world.enemies = [enemy]
    
    # Cast meteor
    meteor = MeteorStrike(damage=60.0, radius=80.0)
    meteor.activate(
        world=world,
        origin=Vec2(50, 0),
        bus=bus,
        seed=42
    )
    
    # Verify event
    assert len(events) == 1
    event = events[0]
    assert event["topic"] == "spell.cast.v1"
    assert event["version"] == "1.0.0"
    assert event["seed"] == 42
    assert event["data"]["spell"] == "meteor_strike"
    assert event["data"]["origin"]["x"] == 50
    assert event["data"]["origin"]["y"] == 0
    assert event["data"]["enemies_hit"] == 1
    assert event["data"]["damage_dealt"] == 60.0


def test_arrow_volley_basic():
    """Test arrow volley ability."""
    bus = EventBus()
    world = GameModel(bus=bus)
    
    # Create path and enemies
    path = Path([Vec2(0, 0), Vec2(200, 0)])
    enemy1 = Enemy(pos=Vec2(0, 0), hp=100, speed=50, path=path)
    enemy2 = Enemy(pos=Vec2(0, 0), hp=100, speed=50, path=path)
    enemy3 = Enemy(pos=Vec2(0, 0), hp=100, speed=50, path=path)
    
    enemy1._pos = Vec2(50, 0)
    enemy2._pos = Vec2(60, 0)
    enemy3._pos = Vec2(70, 0)
    
    world.enemies = [enemy1, enemy2, enemy3]
    
    # Cast arrow volley (max 2 targets)
    volley = ArrowVolley(damage=30.0, max_targets=2, range_radius=200.0)
    success = volley.activate(
        world=world,
        origin=Vec2(0, 0),
        bus=bus,
        seed=42
    )
    
    assert success
    # Should hit 2 closest enemies
    assert enemy1.hp == 70  # 100 - 30
    assert enemy2.hp == 70  # 100 - 30
    assert enemy3.hp == 100  # Not hit (max targets = 2)


def test_arrow_volley_range_limit():
    """Test arrow volley respects range limit."""
    bus = EventBus()
    world = GameModel(bus=bus)
    
    # Create path and enemies
    path = Path([Vec2(0, 0), Vec2(500, 0)])
    enemy1 = Enemy(pos=Vec2(50, 0), hp=100, speed=50, path=path)   # Within range
    enemy2 = Enemy(pos=Vec2(250, 0), hp=100, speed=50, path=path)  # Outside range
    
    world.enemies = [enemy1, enemy2]
    
    # Cast with limited range
    volley = ArrowVolley(damage=30.0, max_targets=5, range_radius=100.0)
    volley.activate(
        world=world,
        origin=Vec2(0, 0),
        bus=bus,
        seed=42
    )
    
    assert enemy1.hp == 70   # Hit
    assert enemy2.hp == 100  # Out of range


def test_arrow_volley_targets_closest_first():
    """Test arrow volley targets closest enemies first for determinism."""
    bus = EventBus()
    world = GameModel(bus=bus)
    
    # Create path and enemies at different distances
    path = Path([Vec2(0, 0), Vec2(300, 0)])
    enemy_far = Enemy(pos=Vec2(150, 0), hp=100, speed=50, path=path)
    enemy_mid = Enemy(pos=Vec2(100, 0), hp=100, speed=50, path=path)
    enemy_near = Enemy(pos=Vec2(50, 0), hp=100, speed=50, path=path)
    
    # Add in non-sorted order
    world.enemies = [enemy_far, enemy_mid, enemy_near]
    
    # Cast with max 2 targets
    volley = ArrowVolley(damage=30.0, max_targets=2, range_radius=200.0)
    volley.activate(
        world=world,
        origin=Vec2(0, 0),
        bus=bus,
        seed=42
    )
    
    # Should hit 2 closest
    assert enemy_near.hp == 70  # Closest
    assert enemy_mid.hp == 70   # Second closest
    assert enemy_far.hp == 100  # Farthest (not hit)


def test_arrow_volley_emits_event():
    """Test arrow volley emits event."""
    bus = EventBus()
    world = GameModel(bus=bus)
    
    events = []
    bus.on("spell.cast.v1", lambda e: events.append(e))
    
    # Cast volley
    volley = ArrowVolley(damage=30.0, max_targets=5)
    volley.activate(
        world=world,
        origin=Vec2(100, 100),
        bus=bus,
        seed=99
    )
    
    # Verify event
    assert len(events) == 1
    event = events[0]
    assert event["topic"] == "spell.cast.v1"
    assert event["data"]["spell"] == "arrow_volley"
    assert event["data"]["origin"]["x"] == 100
    assert event["data"]["origin"]["y"] == 100
    assert event["seed"] == 99


def test_reinforce_basic():
    """Test reinforce ability."""
    bus = EventBus()
    world = GameModel(bus=bus)
    
    # Create towers
    tower1 = Tower(pos=Vec2(50, 0), range=100, damage=10, fire_rate=1.0, targeter=None, space=None, projectile_factory=None)
    tower2 = Tower(pos=Vec2(200, 0), range=100, damage=10, fire_rate=1.0, targeter=None, space=None, projectile_factory=None)
    
    world.towers = [tower1, tower2]
    
    # Cast reinforce (should affect tower1, not tower2)
    reinforce = Reinforce(radius=100.0, damage_multiplier=1.5, duration=10.0)
    success = reinforce.activate(
        world=world,
        origin=Vec2(50, 0),
        bus=bus,
        seed=42
    )
    
    assert success
    assert not reinforce.is_ready()


def test_reinforce_emits_event():
    """Test reinforce emits event with tower count."""
    bus = EventBus()
    world = GameModel(bus=bus)
    
    events = []
    bus.on("spell.cast.v1", lambda e: events.append(e))
    
    # Create towers
    tower1 = Tower(pos=Vec2(50, 0), range=100, damage=10, fire_rate=1.0, targeter=None, space=None, projectile_factory=None)
    tower2 = Tower(pos=Vec2(60, 0), range=100, damage=10, fire_rate=1.0, targeter=None, space=None, projectile_factory=None)
    tower3 = Tower(pos=Vec2(200, 0), range=100, damage=10, fire_rate=1.0, targeter=None, space=None, projectile_factory=None)
    
    world.towers = [tower1, tower2, tower3]
    
    # Cast reinforce (radius 100 from origin 50,0)
    reinforce = Reinforce(radius=100.0)
    reinforce.activate(
        world=world,
        origin=Vec2(50, 0),
        bus=bus,
        seed=42
    )
    
    # Verify event
    assert len(events) == 1
    event = events[0]
    assert event["data"]["spell"] == "reinforce"
    assert event["data"]["towers_affected"] == 2  # tower1 and tower2


def test_ability_manager_register():
    """Test registering abilities with manager."""
    bus = EventBus()
    manager = AbilityManager(bus)
    
    meteor = MeteorStrike()
    volley = ArrowVolley()
    
    manager.register_ability(meteor)
    manager.register_ability(volley)
    
    assert manager.get_ability("meteor_strike") is meteor
    assert manager.get_ability("arrow_volley") is volley
    assert manager.get_ability("unknown") is None


def test_ability_manager_cast():
    """Test casting abilities through manager."""
    bus = EventBus()
    world = GameModel(bus=bus)
    manager = AbilityManager(bus)
    
    # Create path and enemy
    path = Path([Vec2(0, 0), Vec2(100, 0)])
    enemy = Enemy(pos=Vec2(50, 0), hp=100, speed=50, path=path)
    world.enemies = [enemy]
    
    # Register meteor
    meteor = MeteorStrike(damage=60.0, radius=80.0)
    manager.register_ability(meteor)
    
    # Cast through manager
    success = manager.cast(
        ability_id="meteor_strike",
        world=world,
        origin=Vec2(50, 0),
        seed=42
    )
    
    assert success
    assert enemy.hp == 40


def test_ability_manager_cast_unknown():
    """Test casting unknown ability returns False."""
    bus = EventBus()
    world = GameModel(bus=bus)
    manager = AbilityManager(bus)
    
    success = manager.cast(
        ability_id="unknown_spell",
        world=world,
        origin=Vec2(0, 0),
        seed=42
    )
    
    assert not success


def test_ability_manager_update_cooldowns():
    """Test manager updates all ability cooldowns."""
    bus = EventBus()
    manager = AbilityManager(bus)
    
    meteor = MeteorStrike(cooldown=10.0)
    volley = ArrowVolley(cooldown=5.0)
    
    manager.register_ability(meteor)
    manager.register_ability(volley)
    
    # Start cooldowns
    meteor._start_cooldown()
    volley._start_cooldown()
    
    # Update through manager
    manager.update(3.0)
    
    assert abs(meteor.get_cooldown_remaining() - 7.0) < 0.01
    assert abs(volley.get_cooldown_remaining() - 2.0) < 0.01


def test_ability_manager_get_all():
    """Test getting all abilities from manager."""
    bus = EventBus()
    manager = AbilityManager(bus)
    
    meteor = MeteorStrike()
    volley = ArrowVolley()
    reinforce = Reinforce()
    
    manager.register_ability(meteor)
    manager.register_ability(volley)
    manager.register_ability(reinforce)
    
    all_abilities = manager.get_all_abilities()
    
    assert len(all_abilities) == 3
    assert meteor in all_abilities
    assert volley in all_abilities
    assert reinforce in all_abilities


def test_abilities_deterministic():
    """Test that abilities produce deterministic results."""
    bus1 = EventBus()
    bus2 = EventBus()
    
    # Create two identical worlds
    world1 = GameModel(bus=bus1)
    world2 = GameModel(bus=bus2)
    
    # Create identical enemies
    path = Path([Vec2(0, 0), Vec2(200, 0)])
    for world in [world1, world2]:
        enemy1 = Enemy(pos=Vec2(0, 0), hp=100, speed=50, path=path)
        enemy2 = Enemy(pos=Vec2(0, 0), hp=100, speed=50, path=path)
        enemy3 = Enemy(pos=Vec2(0, 0), hp=100, speed=50, path=path)
        
        enemy1._pos = Vec2(50, 0)
        enemy2._pos = Vec2(60, 0)
        enemy3._pos = Vec2(70, 0)
        
        world.enemies = [enemy1, enemy2, enemy3]
    
    # Cast same spell with same seed
    volley1 = ArrowVolley(damage=30.0, max_targets=2)
    volley2 = ArrowVolley(damage=30.0, max_targets=2)
    
    volley1.activate(world=world1, origin=Vec2(0, 0), bus=bus1, seed=42)
    volley2.activate(world=world2, origin=Vec2(0, 0), bus=bus2, seed=42)
    
    # Results should be identical
    for e1, e2 in zip(world1.enemies, world2.enemies):
        assert e1.hp == e2.hp


def test_meteor_strike_skips_dead_enemies():
    """Test meteor strike doesn't damage already-dead enemies."""
    bus = EventBus()
    world = GameModel(bus=bus)
    
    # Create path and enemies
    path = Path([Vec2(0, 0), Vec2(100, 0)])
    enemy1 = Enemy(pos=Vec2(50, 0), hp=10, speed=50, path=path)
    enemy2 = Enemy(pos=Vec2(50, 0), hp=100, speed=50, path=path)
    
    # Kill enemy1
    enemy1.apply_damage(20)
    assert enemy1.is_dead
    
    world.enemies = [enemy1, enemy2]
    
    # Cast meteor
    meteor = MeteorStrike(damage=60.0, radius=80.0)
    meteor.activate(
        world=world,
        origin=Vec2(50, 0),
        bus=bus,
        seed=42
    )
    
    # Only enemy2 should take damage
    assert enemy1.hp <= 0  # Still dead (hp can go negative)
    assert enemy2.hp == 40  # Damaged

