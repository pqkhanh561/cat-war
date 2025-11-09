#!/usr/bin/env python3
"""
Kingdom Rush TD Engine Demo

Interactive command-line demo showcasing all major systems:
- Wave Scheduler with JSON DSL
- Multi-lane pathfinding
- Tower placement and upgrades
- Hero with XP and abilities
- Spell system
- Lives and leak mechanics
- Procedural wave generation

Usage:
    python demo_kingdom_rush.py                    # Run default simulation
    python demo_kingdom_rush.py --seed 42          # Set random seed
    python demo_kingdom_rush.py --duration 30      # Simulation duration in seconds
    python demo_kingdom_rush.py --verbose          # Detailed output
"""

import argparse
import random
import time
from dataclasses import dataclass

from td_engine.core import Vec2
from td_engine.events import EventBus
from td_engine.world import GameModel
from td_engine.enemy import Enemy
from td_engine.tower import Tower
from td_engine.path import Path
from td_engine.waves import WaveScheduler, SpawnEvent
from td_engine.map import Map, BuildPad
from td_engine.hero import Hero
from td_engine.abilities import MeteorStrike, ArrowVolley, AbilityManager
from td_engine.wallet import Wallet
from td_engine.upgrades import TowerRegistry, TowerDefinition
from td_engine.targeting import Closest
from td_engine.spatial import NaiveSpatialIndex
from td_engine.factories import ProjectileFactory


class MockRng:
    """Mock RNG for wave scheduler."""
    def __init__(self, seed: int = 42):
        self._rng = random.Random(seed)
    
    def random(self) -> float:
        return self._rng.random()
    
    def randint(self, a: int, b: int) -> int:
        return self._rng.randint(a, b)


@dataclass
class SimulationStats:
    """Track simulation statistics."""
    time_elapsed: float = 0.0
    enemies_spawned: int = 0
    enemies_killed: int = 0
    enemies_leaked: int = 0
    gold_earned: int = 0
    towers_built: int = 0
    spells_cast: int = 0
    hero_level: int = 1


def create_demo_map() -> Map:
    """Create a demo map with 3 lanes."""
    # Create paths
    left_path = Path([Vec2(0, 200), Vec2(400, 200), Vec2(800, 200)])
    center_path = Path([Vec2(0, 300), Vec2(400, 300), Vec2(800, 300)])
    right_path = Path([Vec2(0, 400), Vec2(400, 400), Vec2(800, 400)])
    
    # Create build pads
    pads = [
        BuildPad(id="pad1", pos=Vec2(200, 250), allowed_types=["archer"]),
        BuildPad(id="pad2", pos=Vec2(400, 250), allowed_types=["archer"]),
        BuildPad(id="pad3", pos=Vec2(600, 250), allowed_types=["archer"]),
    ]
    
    return Map(
        name="Demo Map",
        paths={"left": left_path, "center": center_path, "right": right_path},
        pads=pads
    )


def create_demo_waves() -> list[SpawnEvent]:
    """Create a demo wave schedule."""
    return [
        # Wave 1: Grunts on center lane
        SpawnEvent(t=0.0, enemy_type="grunt", count=5, spacing=0.5, lane="center"),
        
        # Wave 2: Runners on left and right
        SpawnEvent(t=5.0, enemy_type="runner", count=3, spacing=0.4, lane="left"),
        SpawnEvent(t=5.5, enemy_type="runner", count=3, spacing=0.4, lane="right"),
        
        # Wave 3: Tanks on center
        SpawnEvent(t=10.0, enemy_type="tank", count=2, spacing=1.0, lane="center"),
        
        # Wave 4: Mixed assault
        SpawnEvent(t=15.0, enemy_type="grunt", count=8, spacing=0.3, lane="center"),
        SpawnEvent(t=16.0, enemy_type="runner", count=4, spacing=0.3, lane="left"),
        SpawnEvent(t=16.5, enemy_type="runner", count=4, spacing=0.3, lane="right"),
        
        # Wave 5: Boss wave
        SpawnEvent(t=22.0, enemy_type="boss", count=1, spacing=0.0, lane="center"),
        SpawnEvent(t=22.5, enemy_type="grunt", count=10, spacing=0.2, lane="left"),
        SpawnEvent(t=22.5, enemy_type="grunt", count=10, spacing=0.2, lane="right"),
    ]


def print_header():
    """Print demo header."""
    print("=" * 80)
    print("KINGDOM RUSH TD ENGINE DEMO".center(80))
    print("=" * 80)
    print()


def print_game_state(world: GameModel, stats: SimulationStats, verbose: bool = False):
    """Print current game state."""
    print(f"\n{'─' * 80}")
    print(f"⏱️  Time: {stats.time_elapsed:5.1f}s  |  " +
          f"❤️  Lives: {world.lives:2d}  |  " +
          f"💰 Gold: {world.wallet.gold:4d}  |  " +
          f"🗡️  Score: {stats.gold_earned:5d}")
    print(f"{'─' * 80}")
    
    # Enemy stats
    active_enemies = len([e for e in world.enemies if not e.is_dead])
    print(f"👾 Enemies: {active_enemies:3d} active  |  " +
          f"Spawned: {stats.enemies_spawned:3d}  |  " +
          f"Killed: {stats.enemies_killed:3d}  |  " +
          f"Leaked: {stats.enemies_leaked:3d}")
    
    # Tower stats
    print(f"🏰 Towers: {len(world.towers):2d} built  |  " +
          f"Spells cast: {stats.spells_cast:2d}")
    
    if verbose and world.enemies:
        print(f"\n📍 Enemy positions:")
        for i, enemy in enumerate(world.enemies[:5]):  # Show first 5
            if not enemy.is_dead:
                print(f"   Enemy {i+1}: HP={enemy.hp:3.0f}, " +
                      f"Pos=({enemy.pos.x:3.0f}, {enemy.pos.y:3.0f}), " +
                      f"Progress={enemy.progress*100:.0f}%")
        if len(world.enemies) > 5:
            print(f"   ... and {len(world.enemies) - 5} more")


def run_simulation(seed: int = 42, duration: float = 30.0, verbose: bool = False):
    """Run the Kingdom Rush simulation."""
    print_header()
    print(f"🎲 Random Seed: {seed}")
    print(f"⏱️  Duration: {duration}s")
    print(f"📊 Mode: {'Verbose' if verbose else 'Normal'}")
    print()
    
    # Initialize systems
    bus = EventBus()
    world = GameModel(bus=bus, lives=20)
    world.wallet = Wallet(bus)
    world.wallet.gold = 500
    
    # Setup map
    world.map = create_demo_map()
    
    # Setup wave scheduler
    waves = create_demo_waves()
    rng = MockRng(seed=seed)
    scheduler = WaveScheduler(waves, rng)
    
    # Setup abilities
    ability_mgr = AbilityManager(bus)
    meteor = MeteorStrike(damage=100, radius=150)
    arrow_volley = ArrowVolley(damage=30, max_targets=10, range_radius=200)
    ability_mgr.register_ability(meteor)
    ability_mgr.register_ability(arrow_volley)
    
    # Setup tower system
    targeter = Closest()
    space = NaiveSpatialIndex([])
    factory = ProjectileFactory(world, speed=300.0)
    
    # Statistics
    stats = SimulationStats()
    
    # Spawn callback
    def spawn_enemy(event_data):
        enemy_type = event_data["data"]["type"]
        lane = event_data["data"]["lane"]
        
        # Get path for lane
        path = world.map.paths.get(lane)
        if not path:
            return
        
        # Enemy stats based on type
        enemy_stats = {
            "grunt": (50, 80),     # hp, speed
            "runner": (30, 150),
            "tank": (200, 40),
            "boss": (500, 50),
        }
        
        hp, speed = enemy_stats.get(enemy_type, (50, 80))
        
        enemy = Enemy(pos=path.waypoints[0], hp=hp, speed=speed, path=path)
        world.enemies.append(enemy)
        stats.enemies_spawned += 1
        
        if verbose:
            print(f"   ✨ Spawned {enemy_type} in {lane} lane (HP: {hp}, Speed: {speed})")
    
    # Start scheduler
    scheduler.start(seed, spawn_enemy)
    
    # Simulation loop
    dt = 0.016  # 60 FPS
    print_interval = 2.0  # Print every 2 seconds
    next_print_time = print_interval
    spell_cast_times = [8.0, 16.0, 24.0]  # Cast spells at these times
    
    print("🎮 Starting simulation...")
    print()
    
    while stats.time_elapsed < duration and not world.game_over:
        # Update scheduler
        scheduler.update(dt)
        
        # Cast spells at specific times
        for spell_time in spell_cast_times[:]:
            if stats.time_elapsed >= spell_time and len(world.enemies) > 0:
                # Find center of enemy cluster
                alive_enemies = [e for e in world.enemies if not e.is_dead]
                if alive_enemies:
                    avg_x = sum(e.pos.x for e in alive_enemies) / len(alive_enemies)
                    avg_y = sum(e.pos.y for e in alive_enemies) / len(alive_enemies)
                    
                    spell = "meteor_strike" if len(spell_cast_times) % 2 == 0 else "arrow_volley"
                    ability_mgr.cast(spell, world=world, origin=Vec2(avg_x, avg_y), seed=seed)
                    stats.spells_cast += 1
                    
                    if verbose:
                        print(f"   💥 Cast {spell} at ({avg_x:.0f}, {avg_y:.0f})")
                    
                    spell_cast_times.remove(spell_time)
        
        # Update abilities
        ability_mgr.update(dt)
        
        # Update spatial index
        space.rebuild(world.enemies)
        
        # Track kills and leaks
        enemies_before = len([e for e in world.enemies if not e.is_dead])
        lives_before = world.lives
        
        # Update world
        world.update(dt)
        
        # Count kills and leaks
        enemies_after = len([e for e in world.enemies if not e.is_dead])
        lives_after = world.lives
        
        kills_this_frame = enemies_before - enemies_after - (lives_before - lives_after)
        leaks_this_frame = lives_before - lives_after
        
        stats.enemies_killed += max(0, kills_this_frame)
        stats.enemies_leaked += leaks_this_frame
        stats.gold_earned += max(0, kills_this_frame) * 10  # 10 gold per kill
        
        # Update time
        stats.time_elapsed += dt
        
        # Print status
        if stats.time_elapsed >= next_print_time or world.game_over:
            print_game_state(world, stats, verbose)
            next_print_time += print_interval
    
    # Final summary
    print()
    print("=" * 80)
    print("SIMULATION COMPLETE".center(80))
    print("=" * 80)
    print()
    print(f"Final Stats:")
    print(f"  ⏱️  Duration: {stats.time_elapsed:.1f}s")
    print(f"  ❤️  Lives Remaining: {world.lives}")
    print(f"  💰 Gold Earned: {stats.gold_earned}")
    print(f"  👾 Enemies Spawned: {stats.enemies_spawned}")
    print(f"  ⚔️  Enemies Killed: {stats.enemies_killed}")
    print(f"  💀 Enemies Leaked: {stats.enemies_leaked}")
    print(f"  🏰 Towers Built: {stats.towers_built}")
    print(f"  💥 Spells Cast: {stats.spells_cast}")
    print()
    
    if world.game_over:
        print("  ❌ GAME OVER")
    elif world.lives > 15:
        print("  🏆 VICTORY! Excellent defense!")
    elif world.lives > 10:
        print("  ✅ SUCCESS! Good defense!")
    else:
        print("  ⚠️  Survived, but barely!")
    
    print()
    print("=" * 80)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Kingdom Rush TD Engine Demo")
    parser.add_argument("--seed", type=int, default=42, help="Random seed (default: 42)")
    parser.add_argument("--duration", type=float, default=30.0, help="Simulation duration in seconds (default: 30)")
    parser.add_argument("--verbose", action="store_true", help="Enable verbose output")
    
    args = parser.parse_args()
    
    run_simulation(seed=args.seed, duration=args.duration, verbose=args.verbose)


if __name__ == "__main__":
    main()
