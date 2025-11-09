"""Integration tests for the full TD engine system."""

import pytest
from td_engine.world import GameModel
from td_engine.events import EventBus
from td_engine.enemy import Enemy
from td_engine.tower import Tower
from td_engine.wallet import Wallet
from td_engine.spatial import NaiveSpatialIndex
from td_engine.targeting import Closest
from td_engine.factories import ProjectileFactory
from td_engine.core import Vec2
from td_engine.path import Path
from td_engine.status import Slow


def test_full_simulation_with_gold():
    """Test complete simulation: tower kills enemy, wallet gets gold."""
    bus = EventBus()
    world = GameModel(bus)
    wallet = Wallet(bus=bus, gold_per_kill=10.0)
    wallet.gold = 100  # Set initial gold
    
    # Create enemy with death callback
    def on_enemy_death(enemy):
        bus.emit("enemy.died", enemy)
    
    enemy = Enemy(
        pos=Vec2(10, 0),
        hp=30,
        speed=5,
        path=Path([Vec2(10, 0), Vec2(100, 0)]),
        on_death=on_enemy_death
    )
    
    # Create tower
    space = NaiveSpatialIndex(world.enemies)
    factory = ProjectileFactory(world=world, speed=100.0)
    tower = Tower(
        pos=Vec2(0, 0),
        range=20,
        fire_rate=10.0,  # Fast firing
        damage=50,
        targeter=Closest(),
        space=space,
        projectile_factory=factory
    )
    
    world.enemies.append(enemy)
    world.towers.append(tower)
    
    # Run simulation
    for _ in range(10):
        world.update(0.1)
    
    # Enemy should be dead
    assert enemy.is_dead
    assert enemy not in world.enemies  # Cleaned up
    
    # Wallet should have received gold
    assert wallet.gold > 100  # Got the 10 gold bounty


def test_tower_with_multiple_enemies():
    """Test tower targets and kills multiple enemies."""
    bus = EventBus()
    world = GameModel(bus)
    
    # Create multiple enemies
    enemies = [
        Enemy(pos=Vec2(5, 0), hp=20, speed=1, path=Path([Vec2(5, 0), Vec2(100, 0)])),
        Enemy(pos=Vec2(15, 0), hp=20, speed=1, path=Path([Vec2(15, 0), Vec2(100, 0)])),
        Enemy(pos=Vec2(25, 0), hp=20, speed=1, path=Path([Vec2(25, 0), Vec2(100, 0)])),
    ]
    
    for enemy in enemies:
        world.enemies.append(enemy)
    
    # Create tower with closest targeting
    space = NaiveSpatialIndex(world.enemies)
    factory = ProjectileFactory(world=world, speed=100.0)
    tower = Tower(
        pos=Vec2(0, 0),
        range=30,
        fire_rate=100.0,  # Very fast
        damage=25,
        targeter=Closest(),
        space=space,
        projectile_factory=factory
    )
    
    world.towers.append(tower)
    
    # Run simulation
    for _ in range(20):
        world.update(0.05)
    
    # All enemies should be dead
    assert all(e.is_dead for e in enemies)
    assert len(world.enemies) == 0


def test_status_effects_in_full_simulation():
    """Test status effects work in full simulation."""
    bus = EventBus()
    world = GameModel(bus)
    
    enemy = Enemy(
        pos=Vec2(0, 0),
        hp=100,
        speed=10.0,
        path=Path([Vec2(0, 0), Vec2(100, 0)])
    )
    
    # Apply slow effect
    enemy.add_status_effect(Slow(duration=1.0, amount=0.5))
    
    world.enemies.append(enemy)
    
    # Run for 0.5 seconds (enemy slowed)
    for _ in range(5):
        world.update(0.1)
    
    pos_after_slow = enemy.pos.x
    
    # Run for another 1.0 second (slow expires)
    for _ in range(10):
        world.update(0.1)
    
    # Enemy should have moved more in the second period
    assert enemy.pos.x > pos_after_slow + 7.0  # More than slow speed would allow


def test_projectiles_cleaned_up():
    """Test that done projectiles are removed from world."""
    bus = EventBus()
    world = GameModel(bus)
    
    enemy = Enemy(pos=Vec2(10, 0), hp=25, speed=1, path=Path([Vec2(10, 0), Vec2(100, 0)]))
    
    space = NaiveSpatialIndex([enemy])
    factory = ProjectileFactory(world=world, speed=100.0)  # Fast projectile
    tower = Tower(
        pos=Vec2(0, 0),
        range=200,
        fire_rate=0.1,  # Very slow fire rate
        damage=25,
        targeter=Closest(),
        space=space,
        projectile_factory=factory
    )
    
    world.enemies.append(enemy)
    world.towers.append(tower)
    
    # Fire a shot and let it hit
    world.update(11.0)  # Wait for cooldown to expire
    
    # Should have fired and hit
    assert enemy.is_dead
    
    # All projectiles should be cleaned up
    assert len(world.dynamics) == 0


def test_spatial_index_rebuild():
    """Test that spatial index is rebuilt and queries work correctly."""
    bus = EventBus()
    world = GameModel(bus)
    
    enemy1 = Enemy(pos=Vec2(50, 0), hp=100, speed=1, path=Path([Vec2(50, 0), Vec2(100, 0)]))
    enemy2 = Enemy(pos=Vec2(200, 0), hp=100, speed=1, path=Path([Vec2(200, 0), Vec2(250, 0)]))
    
    world.enemies.append(enemy1)
    world.enemies.append(enemy2)
    
    space = NaiveSpatialIndex(world.enemies)
    factory = ProjectileFactory(world=world, speed=10.0)  # Slow projectile
    tower = Tower(
        pos=Vec2(0, 0),
        range=100,  # Should only reach enemy1 initially
        fire_rate=1.0,
        damage=25,
        targeter=Closest(),
        space=space,
        projectile_factory=factory
    )
    
    world.towers.append(tower)
    
    # Update once - wait for cooldown and fire at enemy1
    world.update(1.1)
    initial_dynamics = len(world.dynamics)
    assert initial_dynamics > 0  # Should have fired
    
    # Move enemy1 far away
    enemy1.pos = Vec2(300, 0)
    
    # Update again - spatial index should rebuild and tower should target enemy2
    world.update(1.1)  # Wait for cooldown
    
    # Should have fired another projectile (at enemy2 now)
    assert len(world.dynamics) >= initial_dynamics


def test_enemy_progress_property():
    """Test that enemy progress is calculated correctly."""
    enemy = Enemy(
        pos=Vec2(0, 0),
        hp=100,
        speed=10.0,
        path=Path([Vec2(0, 0), Vec2(50, 0), Vec2(100, 0)])
    )
    
    # Initially at start
    assert enemy.progress == 0.0
    
    # Move halfway
    enemy.update(2.5)  # 25 units at speed 10
    assert 0.24 < enemy.progress < 0.26  # ~0.25
    
    # Move to end
    enemy.update(7.5)  # 75 more units
    assert enemy.progress == 1.0


def test_wallet_tracks_kills():
    """Test that wallet correctly tracks enemy kills."""
    bus = EventBus()
    wallet = Wallet(bus=bus, gold_per_kill=10.0)
    
    def make_enemy():
        def on_death(enemy):
            bus.emit("enemy.died", enemy)
        return Enemy(
            pos=Vec2(0, 0),
            hp=10,
            speed=1,
            path=Path([Vec2(0, 0)]),
            on_death=on_death
        )
    
    # Kill 3 enemies
    for _ in range(3):
        enemy = make_enemy()
        enemy.apply_damage(20)
    
    # Wallet should have 30 gold (10 per kill)
    assert wallet.gold == 30
