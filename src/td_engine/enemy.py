"""Enemy entity that follows a path."""

from dataclasses import dataclass, field
from typing import Optional, Callable
from td_engine.core import Vec2


@dataclass
class Enemy:
    """
    Enemy entity that moves along a predefined path.
    
    Implements IDamageable and IUpdatable protocols.
    """
    pos: Vec2
    hp: float
    speed: float
    path: list[Vec2]
    waypoint: int = 0
    _dead: bool = field(default=False, init=False)
    on_death: Optional[Callable[["Enemy"], None]] = None

    @property
    def is_dead(self) -> bool:
        """Return True if enemy HP is depleted."""
        return self._dead

    def apply_damage(self, amount: float, kind: str = "physical") -> None:
        """
        Apply damage to this enemy.
        
        Args:
            amount: Damage amount
            kind: Damage type (currently unused, for future expansion)
        """
        if self._dead:
            return
        
        self.hp -= amount
        if self.hp <= 0:
            self._dead = True
            if self.on_death is not None:
                self.on_death(self)

    def update(self, dt: float) -> None:
        """
        Move enemy along its path.
        
        Args:
            dt: Time delta in seconds
        """
        if self._dead or self.waypoint >= len(self.path):
            return

        target = self.path[self.waypoint]
        distance_to_target = self.pos.distance_to(target)
        move_distance = self.speed * dt

        if distance_to_target < 1e-9:
            # Already at waypoint, move to next
            self.waypoint += 1
            if self.waypoint < len(self.path):
                self.update(dt)  # Continue moving this frame
        elif move_distance >= distance_to_target:
            # Will reach waypoint this frame
            remaining_time = (move_distance - distance_to_target) / self.speed
            self.pos = target
            self.waypoint += 1
            if self.waypoint < len(self.path):
                self.update(remaining_time)  # Continue with remaining time
        else:
            # Move toward waypoint
            direction = self.pos.direction_to(target)
            self.pos = self.pos + (direction * move_distance)

    def reached_end(self) -> bool:
        """Return True if enemy has reached the end of its path."""
        return self.waypoint >= len(self.path)
