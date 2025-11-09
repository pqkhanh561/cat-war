"""Minimal demo showing basic tower defense simulation."""

from td_engine.core import Vec2
from td_engine.path import Path
from td_engine.events import EventBus
from td_engine.world import GameModel
from td_engine.enemy import Enemy
from td_engine.tower import Tower
from td_engine.spatial import NaiveSpatialIndex
from td_engine.targeting import FirstFound
from td_engine.factories import ProjectileFactory
from td_engine.wallet import Wallet


def main():
    """Run a minimal tower defense simulation."""
    print("=== Minimal TD Engine Demo ===\n")
    
    # Setup
    bus = EventBus()
    world = GameModel(bus)
    wallet = Wallet(bus, gold_per_kill=10)
    
    # Create path
    path = Path([Vec2(0, 100), Vec2(100, 100), Vec2(100, 0)])
    
    # Create enemy with death callback
    enemy = Enemy(
        pos=Vec2(0, 100),
        hp=100,
        speed=20,
        path=path,
        on_death=lambda e: bus.emit("enemy.died", e)
    )
    world.enemies.append(enemy)
    
    # Create tower
    space = NaiveSpatialIndex(world.enemies)
    projectile_factory = ProjectileFactory(world, speed=100)
    
    tower = Tower(
        pos=Vec2(50, 50),
        range=70,
        fire_rate=2.0,
        damage=40,
        targeter=FirstFound(),
        space=space,
        projectile_factory=projectile_factory
    )
    world.towers.append(tower)
    
    # Simulate
    print("Starting simulation...")
    print(f"Initial: Enemy HP={enemy.hp}, Wallet=${wallet.gold}")
    
    dt = 1.0 / 60.0  # 60 FPS
    total_time = 0
    max_time = 10.0
    
    while total_time < max_time and len(world.enemies) > 0:
        world.update(dt)
        total_time += dt
    
    print(f"\nAfter {total_time:.2f}s:")
    print(f"  Remaining enemies: {len(world.enemies)}")
    print(f"  Wallet gold: ${wallet.gold}")
    print(f"  Active projectiles: {len(world.dynamics)}")
    
    if len(world.enemies) == 0:
        print("\n✓ All enemies defeated!")
    else:
        print(f"\n  Enemy HP: {world.enemies[0].hp:.1f}")
    
    print("\nDemo complete.")


if __name__ == "__main__":
    main()
