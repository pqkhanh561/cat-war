"""Factories for creating projectiles."""

from typing import Any
from td_engine.core import Vec2
from td_engine.projectiles import StraightProjectile, ExplosiveProjectile


class ProjectileFactory:
    """Factory for creating straight projectiles."""

    def __init__(self, world: Any, speed: float = 100.0) -> None:
        """
        Initialize projectile factory.
        
        Args:
            world: Game world to add projectiles to
            speed: Projectile speed
        """
        self.world = world
        self.speed = speed

    def spawn(self, origin: Vec2, target: Any, damage: float, **kwargs) -> StraightProjectile:
        """
        Spawn a straight projectile.
        
        Args:
            origin: Starting position
            target: Target entity
            damage: Damage to deal
            **kwargs: Additional parameters
            
        Returns:
            Created projectile
        """
        projectile = StraightProjectile(
            pos=Vec2(origin.x, origin.y),
            target=target,
            speed=self.speed,
            damage=damage
        )
        
        # Use spawn_projectile seam for centralized telemetry
        target_pos = getattr(target, 'pos', None)
        self.world.spawn_projectile(
            projectile,
            tower_pos=origin,
            target_pos=target_pos,
            metadata={"type": "straight", "damage": damage, "speed": self.speed}
        )
        return projectile


class CannonFactory:
    """Factory for creating explosive projectiles."""

    def __init__(self, world: Any, speed: float = 50.0, radius: float = 50.0) -> None:
        """
        Initialize cannon factory.
        
        Args:
            world: Game world to add projectiles to
            speed: Projectile speed
            radius: Explosion radius
        """
        self.world = world
        self.speed = speed
        self.radius = radius

    def spawn(self, origin: Vec2, target: Any, damage: float, **kwargs) -> ExplosiveProjectile:
        """
        Spawn an explosive projectile.
        
        Args:
            origin: Starting position
            target: Target entity
            damage: Damage to deal
            **kwargs: Additional parameters (can override radius)
            
        Returns:
            Created projectile
        """
        radius = kwargs.get('radius', self.radius)
        projectile = ExplosiveProjectile(
            pos=Vec2(origin.x, origin.y),
            target=target,
            speed=self.speed,
            damage=damage,
            radius=radius,
            world_enemies=self.world.enemies
        )
        
        # Use spawn_projectile seam for centralized telemetry
        target_pos = getattr(target, 'pos', None)
        self.world.spawn_projectile(
            projectile,
            tower_pos=origin,
            target_pos=target_pos,
            metadata={"type": "explosive", "damage": damage, "speed": self.speed, "radius": radius}
        )
        return projectile
