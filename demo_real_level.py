"""
Real Level Demo - Play actual game levels from converted assets

This demo loads and simulates real game levels converted from the original assets.

Usage:
    python demo_real_level.py --level 0
    python demo_real_level.py --level 1 --verbose
    python demo_real_level.py --level 2 --duration 60
"""

import argparse
import json
import random
from dataclasses import dataclass
from pathlib import Path
from typing import List

from src.td_engine.core import Vec2
from src.td_engine.enemy import Enemy
from src.td_engine.events import EventBus
from src.td_engine.map import Map
from src.td_engine.path import Path as GamePath
from src.td_engine.waves import WaveScheduler
from src.td_engine.world import GameModel


class MockRng:
    """Mock RNG for deterministic simulation."""
    
    def __init__(self, seed: int = 42):
        self._random = random.Random(seed)
    
    def random(self) -> float:
        return self._random.random()
    
    def randint(self, a: int, b: int) -> int:
        return self._random.randint(a, b)


@dataclass
class LevelStats:
    """Statistics for level simulation."""
    level_id: int
    level_name: str
    duration: float
    enemies_spawned: int
    enemies_killed: int
    enemies_leaked: int
    total_gold_earned: int
    final_gold: int
    final_lives: int
    final_wave: int


def load_level_data(level_id: int) -> tuple:
    """Load level data from converted assets."""
    data_dir = Path("data")
    
    # Load map
    map_file = data_dir / "maps" / f"level{level_id}.json"
    with open(map_file, "r", encoding="utf-8") as f:
        map_data = json.load(f)
    
    # Load waves
    waves_file = data_dir / "waves" / f"level{level_id}.json"
    with open(waves_file, "r", encoding="utf-8") as f:
        waves_data = json.load(f)
    
    # Load enemy definitions (we'll need these for spawning)
    enemies_dir = data_dir / "enemies"
    enemy_defs = {}
    for enemy_file in enemies_dir.glob("*.json"):
        with open(enemy_file, "r", encoding="utf-8") as f:
            enemy_data = json.load(f)
            enemy_defs[enemy_data["id"]] = enemy_data
    
    return map_data, waves_data, enemy_defs


def create_game_from_level(level_id: int, seed: int = 42) -> tuple:
    """Create a GameModel from level data."""
    
    map_data, waves_data, enemy_defs = load_level_data(level_id)
    
    # Create paths from map lanes
    paths = {}
    for lane_name, lane_data in map_data["lanes"].items():
        waypoints = [Vec2(w[0], w[1]) for w in lane_data["waypoints"]]
        paths[lane_name] = GamePath(waypoints)
    
    # Create game model
    rng = MockRng(seed)
    event_bus = EventBus()
    
    initial_lives = map_data.get("initial_lives", 20)
    
    world = GameModel(
        bus=event_bus,
        lives=initial_lives
    )
    
    # Store paths for spawning
    world.paths = paths
    
    # Convert wave data to SpawnEvent objects
    from src.td_engine.waves import SpawnEvent
    spawn_events = [SpawnEvent.from_dict(event_dict) for event_dict in waves_data]
    
    # Create wave scheduler
    scheduler = WaveScheduler(spawn_events, rng)
    
    return world, scheduler, map_data, enemy_defs, rng


def print_level_info(map_data: dict, waves_data: list):
    """Print level information."""
    print("\n" + "=" * 60)
    print(f"📍 Level: {map_data['name']}")
    print(f"🏷️  Level ID: {map_data['level_id']}")
    print(f"💰 Starting Gold: {map_data['initial_gold']}")
    print(f"❤️  Starting Lives: {map_data['initial_lives']}")
    print(f"🛤️  Lanes: {len(map_data['lanes'])}")
    print(f"🌊 Wave Events: {len(waves_data)}")
    print("=" * 60)


def print_game_state(world: GameModel, elapsed: float, verbose: bool = False):
    """Print current game state."""
    print(f"\n⏱️  Time: {elapsed:.1f}s")
    print(f"❤️  Lives: {world.lives}")
    print(f"👾 Enemies: {len(world.enemies)}")
    print(f"🏰 Towers: {len(world.towers)}")
    
    if verbose and world.enemies:
        print("\n  Active Enemies:")
        for enemy in list(world.enemies)[:5]:  # Show first 5
            print(f"    - {enemy.enemy_type} @ ({enemy.pos.x:.0f}, {enemy.pos.y:.0f}) HP: {enemy.hp:.0f}")
        if len(world.enemies) > 5:
            print(f"    ... and {len(world.enemies) - 5} more")


def run_level_simulation(
    level_id: int,
    duration: float = 30.0,
    seed: int = 42,
    verbose: bool = False
) -> LevelStats:
    """Run a complete level simulation."""
    
    # Load and create game
    world, scheduler, map_data, enemy_defs, rng = create_game_from_level(level_id, seed)
    
    # Print level info
    print_level_info(map_data, scheduler.events)
    
    # Track statistics
    enemies_spawned = 0
    enemies_killed = 0
    enemies_leaked = 0
    initial_gold = map_data.get("initial_gold", 500)
    
    # Setup enemy spawning
    def spawn_enemy(spawn_data: dict):
        nonlocal enemies_spawned
        
        # Extract from versioned payload
        data = spawn_data.get("data", spawn_data)
        enemy_type = data["type"]
        lane = data["lane"]
        
        # Get enemy definition
        enemy_def = enemy_defs.get(enemy_type)
        if not enemy_def:
            print(f"⚠️  Unknown enemy type: {enemy_type}")
            return
        
        # Get path for lane
        if lane not in world.paths:
            print(f"⚠️  Unknown lane: {lane}")
            return
        
        path = world.paths[lane]
        
        # Create enemy
        start_pos = path.sample(0.0)  # Start of path
        enemy = Enemy(
            pos=start_pos,
            path=path,
            hp=enemy_def["hp"],
            speed=enemy_def["speed"]
        )
        # Store enemy type and gold reward as attributes
        enemy.enemy_type = enemy_type
        enemy.gold_reward = enemy_def["gold_reward"]
        
        world.enemies.append(enemy)
        enemies_spawned += 1
        
        if verbose:
            print(f"  ✨ Spawned {enemy_type} in lane {lane}")
    
    # Setup event handlers
    def on_enemy_died(event):
        nonlocal enemies_killed
        enemies_killed += 1
    
    def on_enemy_leaked(event):
        nonlocal enemies_leaked
        enemies_leaked += 1
    
    world.bus.on("enemy.died.v1", on_enemy_died)
    world.bus.on("enemy.leaked.v1", on_enemy_leaked)
    
    # Start wave scheduler
    scheduler.start(seed=seed, on_spawn=spawn_enemy)
    
    # Simulation loop
    dt = 0.016  # ~60 FPS
    elapsed = 0.0
    last_print = 0.0
    
    print("\n🎮 Starting simulation...")
    
    while elapsed < duration:
        # Update wave scheduler
        scheduler.update(dt)
        
        # Update game world
        world.update(dt)
        
        elapsed += dt
        
        # Print state every 2 seconds
        if elapsed - last_print >= 2.0:
            print_game_state(world, elapsed, verbose)
            last_print = elapsed
        
        # Check game over
        if world.lives <= 0:
            print("\n💀 GAME OVER - All lives lost!")
            break
    
    # Final statistics
    total_gold_earned = enemies_killed * 10  # Rough estimate
    
    stats = LevelStats(
        level_id=level_id,
        level_name=map_data["name"],
        duration=elapsed,
        enemies_spawned=enemies_spawned,
        enemies_killed=enemies_killed,
        enemies_leaked=enemies_leaked,
        total_gold_earned=total_gold_earned,
        final_gold=initial_gold + total_gold_earned,
        final_lives=world.lives,
        final_wave=scheduler.next_index
    )
    
    # Print final stats
    print("\n" + "=" * 60)
    print("📊 SIMULATION COMPLETE")
    print("=" * 60)
    print(f"Level: {stats.level_name} (Level {stats.level_id})")
    print(f"Duration: {stats.duration:.1f}s")
    print(f"Enemies Spawned: {stats.enemies_spawned}")
    print(f"Enemies Killed: {stats.enemies_killed}")
    print(f"Enemies Leaked: {stats.enemies_leaked}")
    print(f"Final Gold: {stats.final_gold}")
    print(f"Final Lives: {stats.final_lives}")
    print(f"Wave Progress: {stats.final_wave} / {len(scheduler.events)}")
    print("=" * 60)
    
    return stats


def main():
    parser = argparse.ArgumentParser(description="Play real game levels from converted assets")
    parser.add_argument("--level", type=int, default=0, help="Level to play (0-12)")
    parser.add_argument("--duration", type=float, default=30.0, help="Simulation duration in seconds")
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    parser.add_argument("--verbose", action="store_true", help="Verbose output")
    
    args = parser.parse_args()
    
    # Validate level
    if not (0 <= args.level <= 12):
        print(f"❌ Invalid level: {args.level}. Must be between 0 and 12.")
        return
    
    # Check if level data exists
    level_file = Path(f"data/maps/level{args.level}.json")
    if not level_file.exists():
        print(f"❌ Level data not found: {level_file}")
        print("\n💡 Run the asset converter first:")
        print("   python tools/asset_converter.py --all")
        return
    
    print("\n" + "=" * 60)
    print("🎮 REAL LEVEL DEMO - Cat Defense TD Engine")
    print("=" * 60)
    
    # Run simulation
    run_level_simulation(
        level_id=args.level,
        duration=args.duration,
        seed=args.seed,
        verbose=args.verbose
    )


if __name__ == "__main__":
    main()
