"""Projectile entities and factories."""

from dataclasses import dataclass, field
from typing import Any, Optional
from td_engine.core import Vec2


@dataclass
class StraightProjectile:
    """
    Projectile that travels in straight line to target.
    
    Implements IUpdatable and IDynamic protocols.
    """
    pos: Vec2
    target: Any  # IDamageable with pos
    speed: float
    damage: float
    done: bool = field(default=False, init=False)

    def update(self, dt: float) -> None:
        """
        Move toward target and apply damage on arrival.
        
        Args:
            dt: Time delta in seconds
        """
        if self.done:
            return
        
        # Check if target is dead
        if hasattr(self.target, 'is_dead') and self.target.is_dead:
            self.done = True
            return
        
        target_pos = self.target.pos
        distance = self.pos.distance_to(target_pos)
        move_distance = self.speed * dt
        
        if move_distance >= distance:
            # Hit target
            self.target.apply_damage(self.damage)
            self.done = True
        else:
            # Move toward target
            direction = self.pos.direction_to(target_pos)
            self.pos = self.pos + (direction * move_distance)


@dataclass
class ExplosiveProjectile:
    """
    Projectile that explodes on impact dealing AoE damage.
    
    Implements IUpdatable and IDynamic protocols.
    """
    pos: Vec2
    target: Any  # IDamageable with pos
    speed: float
    damage: float
    radius: float
    world_enemies: list  # Reference to world.enemies for AoE
    done: bool = field(default=False, init=False)

    def update(self, dt: float) -> None:
        """
        Move toward target and explode on arrival.
        
        Args:
            dt: Time delta in seconds
        """
        if self.done:
            return
        
        # Check if target is dead
        if hasattr(self.target, 'is_dead') and self.target.is_dead:
            self.done = True
            return
        
        target_pos = self.target.pos
        distance = self.pos.distance_to(target_pos)
        move_distance = self.speed * dt
        
        if move_distance >= distance:
            # Hit target - explode
            self.pos = target_pos
            self._explode()
            self.done = True
        else:
            # Move toward target
            direction = self.pos.direction_to(target_pos)
            self.pos = self.pos + (direction * move_distance)

    def _explode(self) -> None:
        """Apply AoE damage to all enemies in radius."""
        for enemy in self.world_enemies:
            if hasattr(enemy, 'is_dead') and enemy.is_dead:
                continue
            if hasattr(enemy, 'pos'):
                distance = self.pos.distance_to(enemy.pos)
                if distance <= self.radius:
                    enemy.apply_damage(self.damage)
