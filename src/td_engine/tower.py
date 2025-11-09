"""Tower entity that targets and attacks enemies."""

from dataclasses import dataclass, field
from typing import Any, Protocol
from td_engine.core import Vec2


class ProjectileFactory(Protocol):
    """Protocol for projectile factories."""
    def spawn(self, origin: Vec2, target: Any, damage: float, **kwargs) -> Any:
        ...


class Targeter(Protocol):
    """Protocol for targeting strategies."""
    def pick(self, origin: Vec2, radius: float, candidates: Any) -> Any:
        ...


class SpatialIndex(Protocol):
    """Protocol for spatial indices."""
    def query_circle(self, center: Vec2, radius: float) -> Any:
        ...


@dataclass
class Tower:
    """
    Tower that targets and attacks enemies.
    
    Implements IUpdatable protocol.
    """
    pos: Vec2
    range: float
    fire_rate: float  # shots per second
    damage: float
    targeter: Targeter
    space: SpatialIndex
    projectile_factory: ProjectileFactory
    _cd: float = field(default=0.0, init=False)

    def update(self, dt: float) -> None:
        """
        Update tower: cooldown, find target, spawn projectile.
        
        Args:
            dt: Time delta in seconds
        """
        # Update cooldown
        if self._cd > 0:
            self._cd -= dt
        
        # Can't fire if on cooldown
        if self._cd > 0:
            return
        
        # Find target
        candidates = self.space.query_circle(self.pos, self.range)
        target = self.targeter.pick(self.pos, self.range, candidates)
        
        if target is None:
            return
        
        # Spawn projectile
        self.projectile_factory.spawn(self.pos, target, self.damage)
        
        # Reset cooldown
        self._cd = 1.0 / self.fire_rate
