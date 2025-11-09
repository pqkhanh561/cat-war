"""Demo showing projectiles: straight (archer) and explosive (cannon)."""

from td_engine.core import Vec2
from td_engine.path import Path
from td_engine.events import EventBus
from td_engine.world import GameModel
from td_engine.enemy import Enemy
from td_engine.tower import Tower
from td_engine.spatial import NaiveSpatialIndex
from td_engine.targeting import Closest, FirstFound
from td_engine.factories import ProjectileFactory, CannonFactory
from td_engine.wallet import Wallet


def main():
    """Run projectiles demo with archer and cannon towers."""
    print("=== Projectiles Demo: Archer vs Cannon ===\n")
    
    # Setup
    bus = EventBus()
    world = GameModel(bus)
    wallet = Wallet(bus, gold_per_kill=15)
    
    # Create paths
    path1 = Path([Vec2(0, 50), Vec2(200, 50)])
    path2 = Path([Vec2(0, 100), Vec2(200, 100)])
    path3 = Path([Vec2(0, 150), Vec2(200, 150)])
    
    # Create enemies
    enemies_data = [
        (path1, Vec2(0, 50), 80),
        (path1, Vec2(20, 50), 80),
        (path2, Vec2(0, 100), 100),
        (path2, Vec2(30, 100), 100),
        (path3, Vec2(0, 150), 120),
    ]
    
    for path, pos, hp in enemies_data:
        enemy = Enemy(
            pos=pos,
            hp=hp,
            speed=15,
            path=path,
            on_death=lambda e: bus.emit("enemy.died", e)
        )
        world.enemies.append(enemy)
    
    # Create spatial index
    space = NaiveSpatialIndex(world.enemies)
    
    # Archer tower (fast single-target)
    archer = Tower(
        pos=Vec2(80, 100),
        range=80,
        fire_rate=3.0,  # Fast fire rate
        damage=30,
        targeter=Closest(),
        space=space,
        projectile_factory=ProjectileFactory(world, speed=150)
    )
    world.towers.append(archer)
    
    # Cannon tower (slow AoE)
    cannon = Tower(
        pos=Vec2(140, 100),
        range=100,
        fire_rate=0.5,  # Slow fire rate
        damage=40,
        targeter=FirstFound(),
        space=space,
        projectile_factory=CannonFactory(world, speed=80, radius=40)
    )
    world.towers.append(cannon)
    
    # Simulate
    print(f"Starting simulation with {len(world.enemies)} enemies...")
    print("  Archer: fast single-target (3 shots/sec, 30 dmg)")
    print("  Cannon: slow AoE (0.5 shots/sec, 40 dmg, radius 40)\n")
    
    dt = 1.0 / 60.0  # 60 FPS
    total_time = 0
    max_time = 15.0
    
    snapshot_times = [3, 6, 9, 12]
    next_snapshot = 0
    
    while total_time < max_time:
        world.update(dt)
        total_time += dt
        
        # Print snapshots
        if next_snapshot < len(snapshot_times) and total_time >= snapshot_times[next_snapshot]:
            print(f"t={total_time:.1f}s: {len(world.enemies)} enemies, ${wallet.gold} gold, {len(world.dynamics)} projectiles")
            next_snapshot += 1
        
        # Stop if all enemies dead
        if len(world.enemies) == 0:
            break
    
    print(f"\n=== Final Results (t={total_time:.2f}s) ===")
    print(f"  Remaining enemies: {len(world.enemies)}")
    print(f"  Wallet gold: ${wallet.gold}")
    print(f"  Kills: {int(wallet.gold / 15)}")
    
    if len(world.enemies) == 0:
        print("\n✓ Victory! All enemies defeated!")
    else:
        print(f"\n  {len(world.enemies)} enemies survived")
        for i, enemy in enumerate(world.enemies[:3]):
            print(f"    Enemy {i+1}: HP={enemy.hp:.1f}, pos=({enemy.pos.x:.0f}, {enemy.pos.y:.0f})")
    
    print("\nDemo complete.")


if __name__ == "__main__":
    main()
