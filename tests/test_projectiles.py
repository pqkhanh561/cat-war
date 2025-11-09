"""Tests for projectiles.py module."""

import pytest
from td_engine.projectiles import StraightProjectile, ExplosiveProjectile
from td_engine.enemy import Enemy
from td_engine.core import Vec2
from td_engine.path import Path


def test_straight_projectile_hits_target():
    """Test that straight projectile moves and damages target."""
    enemy = Enemy(pos=Vec2(20, 0), hp=100, speed=5, path=Path([Vec2(20, 0)]))
    projectile = StraightProjectile(
        pos=Vec2(0, 0),
        target=enemy,
        speed=20,
        damage=30
    )
    
    # Should not be done initially
    assert not projectile.done
    
    # Update for 0.5 seconds = 10 units movement
    projectile.update(0.5)
    assert not projectile.done
    assert abs(projectile.pos.x - 10.0) < 0.1
    
    # Update for another 0.5 seconds = reach target at 20
    projectile.update(0.5)
    assert projectile.done
    assert enemy.hp == 70  # 100 - 30


def test_straight_projectile_one_shot_hit():
    """Test projectile that reaches target in single update."""
    enemy = Enemy(pos=Vec2(5, 0), hp=100, speed=5, path=Path([Vec2(5, 0)]))
    projectile = StraightProjectile(
        pos=Vec2(0, 0),
        target=enemy,
        speed=100,
        damage=25
    )
    
    projectile.update(0.1)  # Move 10 units, reach target at 5
    
    assert projectile.done
    assert enemy.hp == 75


def test_straight_projectile_target_dies():
    """Test projectile marks done if target dies."""
    enemy = Enemy(pos=Vec2(10, 0), hp=10, speed=5, path=Path([Vec2(10, 0)]))
    projectile = StraightProjectile(
        pos=Vec2(0, 0),
        target=enemy,
        speed=5,
        damage=30
    )
    
    # Kill enemy
    enemy.apply_damage(20)
    
    # Projectile should mark done
    projectile.update(0.1)
    assert projectile.done


def test_explosive_projectile_aoe_damage():
    """Test explosive projectile deals AoE damage."""
    enemies = [
        Enemy(pos=Vec2(10, 0), hp=100, speed=5, path=Path([Vec2(10, 0)])),
        Enemy(pos=Vec2(13, 0), hp=100, speed=5, path=Path([Vec2(13, 0)])),
        Enemy(pos=Vec2(20, 0), hp=100, speed=5, path=Path([Vec2(20, 0)])),
    ]
    
    projectile = ExplosiveProjectile(
        pos=Vec2(0, 0),
        target=enemies[0],
        speed=100,
        damage=40,
        radius=5,
        world_enemies=enemies
    )
    
    # Move to target and explode
    projectile.update(0.2)  # 20 units, reaches target
    
    assert projectile.done
    # Enemy at 10 should be hit (direct target)
    assert enemies[0].hp == 60
    # Enemy at 13 should be hit (distance 3 < radius 5)
    assert enemies[1].hp == 60
    # Enemy at 20 should NOT be hit (distance 10 > radius 5)
    assert enemies[2].hp == 100


def test_explosive_projectile_ignores_dead():
    """Test explosive projectile doesn't damage dead enemies."""
    enemies = [
        Enemy(pos=Vec2(10, 0), hp=100, speed=5, path=Path([Vec2(10, 0)])),
        Enemy(pos=Vec2(12, 0), hp=10, speed=5, path=Path([Vec2(12, 0)])),
    ]
    
    # Kill second enemy
    enemies[1].apply_damage(20)
    
    projectile = ExplosiveProjectile(
        pos=Vec2(0, 0),
        target=enemies[0],
        speed=100,
        damage=30,
        radius=10,
        world_enemies=enemies
    )
    
    projectile.update(0.2)
    
    # First enemy should be damaged
    assert enemies[0].hp == 70
    # Second (dead) enemy HP shouldn't change from -10
    assert enemies[1].hp == -10


def test_explosive_projectile_target_dies_early():
    """Test explosive projectile stops if target dies."""
    enemy = Enemy(pos=Vec2(10, 0), hp=10, speed=5, path=Path([Vec2(10, 0)]))
    projectile = ExplosiveProjectile(
        pos=Vec2(0, 0),
        target=enemy,
        speed=5,
        damage=30,
        radius=5,
        world_enemies=[enemy]
    )
    
    # Kill target
    enemy.apply_damage(20)
    
    projectile.update(0.1)
    
    assert projectile.done
