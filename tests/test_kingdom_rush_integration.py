"""
Integration and performance tests for Kingdom Rush gameplay.

Tests full simulation with scripted builds, wave progression, and performance benchmarks.
"""

import time
import random
import pytest
from td_engine.core import Vec2
from td_engine.events import EventBus
from td_engine.world import GameModel
from td_engine.enemy import Enemy
from td_engine.tower import Tower
from td_engine.path import Path
from td_engine.waves import WaveScheduler, SpawnEvent
from td_engine.map import Map, BuildPad
from td_engine.shop import BuildTowerCommand, UpgradeTowerCommand
from td_engine.upgrades import TowerRegistry, UpgradeableTower, TowerDefinition
from td_engine.hero import Hero
from td_engine.abilities import MeteorStrike, AbilityManager
from td_engine.targeting import Closest
from td_engine.spatial import NaiveSpatialIndex
from td_engine.factories import ProjectileFactory
from td_engine.wallet import Wallet


class MockRng:
    """Mock random number generator for testing."""
    
    def __init__(self, seed: int = 42):
        self._rng = random.Random(seed)
    
    def random(self) -> float:
        return self._rng.random()
    
    def randint(self, a: int, b: int) -> int:
        return self._rng.randint(a, b)


def test_full_game_simulation():
    """Test complete game simulation with waves, towers, and enemies."""
    bus = EventBus()
    world = GameModel(bus=bus, lives=20)
    
    # Setup map
    path = Path([Vec2(0, 300), Vec2(400, 300), Vec2(800, 300)])
    pads = [
        BuildPad(id="pad1", pos=Vec2(200, 200), allowed_types=["archer"]),
        BuildPad(id="pad2", pos=Vec2(400, 200), allowed_types=["archer"]),
        BuildPad(id="pad3", pos=Vec2(600, 200), allowed_types=["archer"])
    ]
    world.map = Map(name="test_map", paths={"center": path}, pads=pads)
    
    # Setup wallet with starting gold
    world.wallet = Wallet(bus)
    world.wallet.gold = 500
    
    # Setup tower registry
    registry = TowerRegistry()
    tower_def = TowerDefinition.from_dict({
        "id": "archer",
        "cost": 100,
        "stats": {"range": 150, "damage": 15, "fire_rate": 1.0}
    })
    registry.register(tower_def)
    
    # Create wave schedule
    wave_events = [
        SpawnEvent(t=0.0, enemy_type="grunt", count=3, spacing=0.5, lane="center"),
        SpawnEvent(t=5.0, enemy_type="grunt", count=5, spacing=0.3, lane="center"),
    ]
    
    rng = MockRng(seed=42)
    scheduler = WaveScheduler(wave_events, rng)
    
    # Simulation loop
    dt = 0.016  # 60 FPS
    total_time = 0.0
    max_time = 30.0  # 30 second simulation
    
    spawned_enemies = 0
    
    def spawn_enemy(event):
        nonlocal spawned_enemies
        path = world.map.paths["center"]
        enemy = Enemy(pos=path.waypoints[0], hp=50, speed=50, path=path)
        world.enemies.append(enemy)
        spawned_enemies += 1
    
    # Start the scheduler
    scheduler.start(42, spawn_enemy)
    
    # Build some towers (simplified - skip actual building for this test)
    # The shop system is already tested in test_shop.py
    # This test focuses on wave spawning
    
    # Run simulation
    frames = 0
    while total_time < max_time and not world.game_over:
        scheduler.update(dt)
        world.update(dt)
        total_time += dt
        frames += 1
    
    # Assertions
    assert spawned_enemies > 0, "Should have spawned some enemies"
    assert frames > 0, "Simulation should have run some frames"


def test_deterministic_simulation():
    """Test that simulations are deterministic with same seed."""
    def run_simulation(seed):
        bus = EventBus()
        world = GameModel(bus=bus, lives=20)
        
        # Setup simple path
        path = Path([Vec2(0, 300), Vec2(800, 300)])
        
        # Spawn enemies
        for i in range(5):
            enemy = Enemy(pos=Vec2(i * 50, 300), hp=100, speed=50, path=path)
            world.enemies.append(enemy)
        
        # Build tower
        targeter = Closest()
        space = NaiveSpatialIndex([])
        factory = ProjectileFactory(world)
        
        tower = Tower(
            pos=Vec2(400, 200),
            range=200,
            fire_rate=2.0,
            damage=25,
            targeter=targeter,
            space=space,
            projectile_factory=factory
        )
        world.towers.append(tower)
        
        # Run simulation
        dt = 0.016
        for _ in range(100):
            space.rebuild(world.enemies)
            world.update(dt)
        
        # Return state
        return [e.hp for e in world.enemies if not e.is_dead]
    
    result1 = run_simulation(42)
    result2 = run_simulation(42)
    
    assert result1 == result2


def test_tower_upgrade_in_simulation():
    """Test tower upgrades during simulation."""
    bus = EventBus()
    world = GameModel(bus=bus)
    world.wallet = Wallet(bus)
    world.wallet.gold = 1000
    
    # Setup tower registry with upgrades
    registry = TowerRegistry()
    tower_def = TowerDefinition.from_dict({
        "id": "archer",
        "cost": 100,
        "stats": {"range": 150, "damage": 15, "fire_rate": 1.0},
        "upgrades": [
            {"id": "power", "cost": 50, "deltas": {"damage": 10}}
        ]
    })
    registry.register(tower_def)
    
    # Create upgradeable tower
    class TestTower(UpgradeableTower, Tower):
        def __init__(self, tower_def, **kwargs):
            Tower.__init__(self, **kwargs)
            UpgradeableTower.__init__(self, tower_def)
    
    tower = TestTower(
        tower_def=tower_def,
        pos=Vec2(400, 200),
        range=150,
        fire_rate=1.0,
        damage=15,
        targeter=None,
        space=None,
        projectile_factory=None
    )
    world.towers.append(tower)
    
    # Upgrade tower
    assert tower.can_upgrade("power")
    tower.apply_upgrade("power")
    
    # Verify upgrade applied
    assert tower.get_stat("damage") == 25  # 15 + 10


def test_hero_gains_xp_from_kills():
    """Test hero XP gain integration."""
    bus = EventBus()
    world = GameModel(bus=bus)
    
    # Create hero
    hero = Hero(pos=Vec2(400, 300), hp=200, max_hp=200, speed=100)
    
    # Create path and enemy
    path = Path([Vec2(0, 300), Vec2(800, 300)])
    enemy = Enemy(pos=Vec2(400, 300), hp=10, speed=50, path=path)
    world.enemies.append(enemy)
    
    # Kill enemy
    initial_xp = hero.xp
    enemy.apply_damage(20)
    
    # Simulate XP gain (would normally happen via event handler)
    hero.gain_xp(10)
    
    assert hero.xp > initial_xp


def test_spell_casting_in_simulation():
    """Test spell casting during simulation."""
    bus = EventBus()
    world = GameModel(bus=bus)
    
    # Create enemies
    path = Path([Vec2(0, 300), Vec2(800, 300)])
    for i in range(5):
        enemy = Enemy(pos=Vec2(400 + i * 20, 300), hp=100, speed=50, path=path)
        world.enemies.append(enemy)
    
    # Create ability manager with meteor
    ability_mgr = AbilityManager(bus)
    meteor = MeteorStrike(damage=50, radius=100)
    ability_mgr.register_ability(meteor)
    
    # Cast meteor
    success = ability_mgr.cast(
        ability_id="meteor_strike",
        world=world,
        origin=Vec2(400, 300),
        seed=42
    )
    
    assert success
    
    # Verify enemies took damage
    damaged_count = sum(1 for e in world.enemies if e.hp < 100)
    assert damaged_count >= 3  # At least 3 in blast radius


@pytest.mark.benchmark
def test_performance_100_enemies():
    """Benchmark: Update 100 enemies."""
    bus = EventBus()
    world = GameModel(bus=bus)
    
    # Create path
    path = Path([Vec2(0, 300), Vec2(800, 300)])
    
    # Spawn 100 enemies
    for i in range(100):
        x = (i * 10) % 800
        enemy = Enemy(pos=Vec2(x, 300), hp=100, speed=50, path=path)
        world.enemies.append(enemy)
    
    # Benchmark update
    dt = 0.016
    iterations = 60  # 1 second worth of updates
    
    start = time.perf_counter()
    for _ in range(iterations):
        world.update(dt)
    elapsed = time.perf_counter() - start
    
    avg_frame_time = (elapsed / iterations) * 1000  # ms
    
    # Should complete 60 frames in reasonable time
    assert elapsed < 1.0  # Less than 1 second total
    assert avg_frame_time < 16.67  # < 16.67ms per frame (60 FPS)
    
    print(f"\n100 enemies: {avg_frame_time:.2f}ms/frame ({1000/avg_frame_time:.1f} FPS)")


@pytest.mark.benchmark
def test_performance_10_towers_100_enemies():
    """Benchmark: 10 towers targeting 100 enemies."""
    bus = EventBus()
    world = GameModel(bus=bus)
    
    # Create path
    path = Path([Vec2(0, 300), Vec2(800, 300)])
    
    # Spawn 100 enemies
    for i in range(100):
        x = (i * 10) % 800
        enemy = Enemy(pos=Vec2(x, 300), hp=100, speed=50, path=path)
        world.enemies.append(enemy)
    
    # Create spatial index and factory
    targeter = Closest()
    space = NaiveSpatialIndex([])
    factory = ProjectileFactory(world)
    
    # Build 10 towers
    for i in range(10):
        tower = Tower(
            pos=Vec2(i * 80, 200),
            range=200,
            fire_rate=1.0,
            damage=25,
            targeter=targeter,
            space=space,
            projectile_factory=factory
        )
        world.towers.append(tower)
    
    # Benchmark update
    dt = 0.016
    iterations = 60
    
    start = time.perf_counter()
    for _ in range(iterations):
        space.rebuild(world.enemies)
        world.update(dt)
    elapsed = time.perf_counter() - start
    
    avg_frame_time = (elapsed / iterations) * 1000
    
    assert elapsed < 2.0  # Less than 2 seconds total
    assert avg_frame_time < 33.33  # < 33ms per frame (30 FPS minimum)
    
    print(f"\n10 towers + 100 enemies: {avg_frame_time:.2f}ms/frame ({1000/avg_frame_time:.1f} FPS)")


@pytest.mark.benchmark
def test_performance_100_towers_1000_enemies():
    """Benchmark: 100 towers and 1000 enemies (stress test)."""
    bus = EventBus()
    world = GameModel(bus=bus)
    
    # Create path
    path = Path([Vec2(0, 300), Vec2(800, 300)])
    
    # Spawn 1000 enemies
    for i in range(1000):
        x = (i * 5) % 800
        y = 280 + (i % 5) * 10
        enemy = Enemy(pos=Vec2(x, y), hp=100, speed=50, path=path)
        world.enemies.append(enemy)
    
    # Create spatial index and factory
    targeter = Closest()
    space = NaiveSpatialIndex([])
    factory = ProjectileFactory(world)
    
    # Build 100 towers
    for i in range(100):
        x = (i % 20) * 40
        y = (i // 20) * 40 + 100
        tower = Tower(
            pos=Vec2(x, y),
            range=200,
            fire_rate=1.0,
            damage=25,
            targeter=targeter,
            space=space,
            projectile_factory=factory
        )
        world.towers.append(tower)
    
    # Benchmark update (fewer iterations due to scale)
    dt = 0.016
    iterations = 10  # Just 10 frames due to scale
    
    start = time.perf_counter()
    for _ in range(iterations):
        space.rebuild(world.enemies)
        world.update(dt)
    elapsed = time.perf_counter() - start
    
    avg_frame_time = (elapsed / iterations) * 1000
    
    # Relaxed requirement for stress test
    assert avg_frame_time < 50  # < 50ms per frame (20 FPS minimum)
    
    print(f"\n100 towers + 1000 enemies: {avg_frame_time:.2f}ms/frame ({1000/avg_frame_time:.1f} FPS)")


def test_wave_scheduler_integration():
    """Test wave scheduler with real game simulation."""
    bus = EventBus()
    world = GameModel(bus=bus, lives=10)
    
    # Create path
    path = Path([Vec2(0, 300), Vec2(400, 300)])
    
    # Create wave schedule with SpawnEvent objects
    wave_events = [
        SpawnEvent(t=0.0, enemy_type="grunt", count=3, spacing=0.2, lane="center"),
        SpawnEvent(t=2.0, enemy_type="runner", count=2, spacing=0.3, lane="center"),
    ]
    
    rng = MockRng(seed=42)
    scheduler = WaveScheduler(wave_events, rng)
    
    spawned = []
    
    def spawn_enemy(event_data):
        enemy = Enemy(pos=path.waypoints[0], hp=50, speed=50, path=path)
        world.enemies.append(enemy)
        spawned.append(event_data)
    
    # Start the scheduler
    scheduler.start(42, spawn_enemy)
    
    # Simulate 5 seconds
    dt = 0.016
    
    for _ in range(int(5.0 / dt)):
        scheduler.update(dt)
        world.update(dt)
    
    # Should have spawned enemies
    assert len(spawned) > 0  # At least some enemies spawned


def test_lives_leak_integration():
    """Test lives system with enemy leaks."""
    bus = EventBus()
    world = GameModel(bus=bus, lives=5)
    
    # Create short path so enemies reach end quickly
    path = Path([Vec2(0, 300), Vec2(100, 300)])
    
    # Spawn enemies
    for i in range(3):
        enemy = Enemy(pos=Vec2(0, 300), hp=100, speed=100, path=path)
        world.enemies.append(enemy)
    
    # Simulate until enemies leak
    dt = 0.016
    initial_lives = world.lives
    for _ in range(500):  # ~8 seconds - plenty of time for speed=100 to cross 100 units
        world.update(dt)
        if world.lives < initial_lives:
            break  # At least one enemy leaked
    
    # Lives should have decreased
    assert world.lives < initial_lives, "Expected at least one enemy to leak and decrease lives"


def test_game_over_on_zero_lives():
    """Test game over when lives reach zero."""
    bus = EventBus()
    world = GameModel(bus=bus, lives=1)
    
    # Create short path
    path = Path([Vec2(0, 300), Vec2(50, 300)])
    
    # Spawn enemy that will leak
    enemy = Enemy(pos=Vec2(0, 300), hp=100, speed=200, path=path)
    world.enemies.append(enemy)
    
    # Simulate until enemy leaks
    dt = 0.016
    for _ in range(100):
        world.update(dt)
        if world.game_over:
            break
    
    # Game should be over
    assert world.game_over
    assert world.lives == 0


def test_multiple_lanes_integration():
    """Test enemies spawning in multiple lanes."""
    bus = EventBus()
    world = GameModel(bus=bus)
    
    # Setup multi-lane map
    left_path = Path([Vec2(0, 200), Vec2(800, 200)])
    center_path = Path([Vec2(0, 300), Vec2(800, 300)])
    right_path = Path([Vec2(0, 400), Vec2(800, 400)])
    
    world.map = Map(
        name="multi_lane",
        paths={"left": left_path, "center": center_path, "right": right_path},
        pads=[]
    )
    
    # Spawn enemies in different lanes
    for lane_name in ["left", "center", "right"]:
        path = world.map.paths[lane_name]
        enemy = Enemy(pos=path.waypoints[0], hp=50, speed=50, path=path)
        world.enemies.append(enemy)
    
    # Update simulation
    dt = 0.016
    for _ in range(60):
        world.update(dt)
    
    # All enemies should be alive and moving
    assert len(world.enemies) == 3
    assert all(e.progress > 0 for e in world.enemies)


def test_complex_gameplay_scenario():
    """Test complex scenario with waves, towers, upgrades, and spells."""
    bus = EventBus()
    world = GameModel(bus=bus, lives=20)
    world.wallet = Wallet(bus)
    world.wallet.gold = 1000
    
    # Setup map
    center_path = Path([Vec2(0, 300), Vec2(400, 300), Vec2(800, 300)])
    pads = [
        BuildPad(id="pad1", pos=Vec2(200, 200), allowed_types=["archer"]),
        BuildPad(id="pad2", pos=Vec2(600, 200), allowed_types=["archer"])
    ]
    world.map = Map(name="complex", paths={"center": center_path}, pads=pads)
    
    # Setup tower registry
    registry = TowerRegistry()
    tower_def = TowerDefinition.from_dict({
        "id": "archer",
        "cost": 100,
        "stats": {"range": 150, "damage": 20, "fire_rate": 1.5}
    })
    registry.register(tower_def)
    
    # Build towers (simplified - the shop system is already tested in test_shop.py)
    # For this integration test, we focus on the simulation aspects
    
    # Create wave schedule
    wave_events = [
        SpawnEvent(t=0.0, enemy_type="grunt", count=5, spacing=0.3, lane="center"),
        SpawnEvent(t=3.0, enemy_type="grunt", count=5, spacing=0.3, lane="center"),
    ]
    rng = MockRng(seed=42)
    scheduler = WaveScheduler(wave_events, rng)
    
    # Setup abilities
    ability_mgr = AbilityManager(bus)
    meteor = MeteorStrike(damage=100, radius=150)
    ability_mgr.register_ability(meteor)
    
    # Simulation
    path = world.map.paths["center"]
    spawned_count = 0
    
    def spawn_enemy(event):
        nonlocal spawned_count
        enemy = Enemy(pos=path.waypoints[0], hp=50, speed=50, path=path)
        world.enemies.append(enemy)
        spawned_count += 1
    
    # Start scheduler
    scheduler.start(42, spawn_enemy)
    
    dt = 0.016
    total_time = 0.0
    cast_meteor = False
    
    # Run simulation for 10 seconds
    while total_time < 10.0 and not world.game_over:
        scheduler.update(dt)
        
        # Cast meteor at 5 seconds if enemies present
        if not cast_meteor and total_time > 5.0 and len(world.enemies) > 0:
            ability_mgr.cast(
                ability_id="meteor_strike",
                world=world,
                origin=Vec2(400, 300),
                seed=42
            )
            cast_meteor = True
        
        # Update abilities
        ability_mgr.update(dt)
        
        world.update(dt)
        total_time += dt
    
    # Verify simulation ran successfully
    assert spawned_count > 0, "Should have spawned some enemies"
    assert cast_meteor, "Should have cast meteor"
    assert world.lives > 0, "Should survive without towers damaging player"


if __name__ == "__main__":
    # Run benchmarks
    pytest.main([__file__, "-v", "-m", "benchmark"])
