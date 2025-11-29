"""Tower entity that targets and attacks enemies."""

from dataclasses import dataclass, field
from typing import Any
from td_engine.core import Vec2, ISpatialIndex, IProjectileFactory
from td_engine.utils import Cooldown


class Targeter:
    """Protocol for targeting strategies (duck-typed)."""
    def pick(self, origin: Vec2, radius: float, candidates: Any) -> Any:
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
    space: ISpatialIndex
    projectile_factory: IProjectileFactory
    _cooldown: Cooldown = field(default_factory=Cooldown, init=False)

    def update(self, dt: float) -> None:
        """
        Update tower: cooldown, find target, spawn projectile.

        Args:
            dt: Time delta in seconds
        """
        # Update cooldown
        self._cooldown.update(dt)

        # Can't fire if on cooldown
        if not self._cooldown.is_ready:
            return

        # Find target
        candidates = self.space.query_circle(self.pos, self.range)
        target = self.targeter.pick(self.pos, self.range, candidates)

        if target is None:
            return

        # Spawn projectile
        self.projectile_factory.spawn(self.pos, target, self.damage)

        # Reset cooldown
        self._cooldown.start(1.0 / self.fire_rate)
