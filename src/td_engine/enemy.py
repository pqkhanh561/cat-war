"""Enemy entity that follows a path."""

from dataclasses import dataclass, field
from typing import Optional, Callable, TYPE_CHECKING
from td_engine.core import Vec2
from td_engine.path import Path
from td_engine.status import Slow, Stun, DamageOverTime

if TYPE_CHECKING:
    from td_engine.status import IStatusEffect


@dataclass
class Enemy:
    """
    Enemy entity that moves along a predefined path.
    
    Implements IDamageable and IUpdatable protocols.
    Supports status effects that modify behavior.
    """
    pos: Vec2
    hp: float
    speed: float
    path: Path
    waypoint: int = 0
    _distance_traveled: float = field(default=0.0, init=False)
    _dead: bool = field(default=False, init=False)
    on_death: Optional[Callable[["Enemy"], None]] = None
    status_effects: list["IStatusEffect"] = field(default_factory=list)

    @property
    def is_dead(self) -> bool:
        """Return True if enemy HP is depleted."""
        return self._dead
    
    @property
    def progress(self) -> float:
        """
        Return progress along path (0.0 to 1.0).
        
        Returns 0.0 at start, 1.0 at end or beyond.
        """
        if self.path.total_length < 1e-9:
            return 1.0
        return min(1.0, self._distance_traveled / self.path.total_length)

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
        Move enemy along its path, applying status effects.
        
        Args:
            dt: Time delta in seconds
        """
        if self._dead or self.waypoint >= len(self.path.waypoints):
            return

        # Apply DOT damage from status effects BEFORE updating them
        self._apply_status_damage(dt)

        # Update and clean up expired status effects
        self._update_status_effects(dt)

        # Move with status effects applied
        self._move(dt)

    def _move(self, dt: float) -> None:
        """
        Internal movement logic without status effect updates.
        
        Args:
            dt: Time delta in seconds
        """
        if self._dead or self.waypoint >= len(self.path.waypoints):
            return

        # Calculate effective speed with status effects
        effective_speed = self._calculate_effective_speed()

        target = self.path.waypoints[self.waypoint]
        distance_to_target = self.pos.distance_to(target)
        move_distance = effective_speed * dt

        if distance_to_target < 1e-9:
            # Already at waypoint, move to next
            self.waypoint += 1
            if self.waypoint < len(self.path.waypoints):
                self._move(dt)  # Continue moving this frame
        elif move_distance >= distance_to_target:
            # Will reach waypoint this frame
            self._distance_traveled += distance_to_target
            remaining_time = (move_distance - distance_to_target) / effective_speed if effective_speed > 0 else 0
            self.pos = target
            self.waypoint += 1
            if self.waypoint < len(self.path.waypoints):
                self._move(remaining_time)  # Continue with remaining time
        else:
            # Move toward waypoint
            direction = self.pos.direction_to(target)
            self.pos = self.pos + (direction * move_distance)
            self._distance_traveled += move_distance

    def _update_status_effects(self, dt: float) -> None:
        """
        Update all status effects and remove expired ones.
        
        Applies stacking rules after update.
        
        Args:
            dt: Time delta in seconds
        """
        from td_engine.status import apply_stacking_rules
        
        for effect in self.status_effects:
            effect.update(dt)
        
        # Remove expired effects
        self.status_effects = [e for e in self.status_effects if not e.is_expired]
        
        # Apply stacking rules
        self.status_effects = apply_stacking_rules(self.status_effects)

    def _calculate_effective_speed(self) -> float:
        """
        Calculate speed after applying all status effect modifiers.
        
        Slows stack multiplicatively with a minimum cap of 10% speed.
        
        Returns:
            Effective speed (may be 0 if stunned)
        """
        from td_engine.status import MIN_SLOW_MULTIPLIER
        
        speed_multiplier = 1.0
        
        for effect in self.status_effects:
            # Check for Slow effects
            if isinstance(effect, Slow):
                speed_multiplier *= effect.amount
            # Check for Stun effects (completely stops movement)
            elif isinstance(effect, Stun):
                return 0.0
        
        # Enforce minimum speed cap
        speed_multiplier = max(speed_multiplier, MIN_SLOW_MULTIPLIER)
        
        return self.speed * speed_multiplier

    def _apply_status_damage(self, dt: float) -> None:
        """
        Apply damage-over-time from status effects.
        
        Args:
            dt: Time delta in seconds
        """
        for effect in self.status_effects:
            if isinstance(effect, DamageOverTime):
                damage = effect.damage_per_second * dt
                self.apply_damage(damage, kind="dot")

    def reached_end(self) -> bool:
        """Return True if enemy has reached the end of its path."""
        return self.waypoint >= len(self.path.waypoints)

    def add_status_effect(self, effect: "IStatusEffect") -> None:
        """
        Add a status effect to this enemy.
        
        Args:
            effect: The status effect to add
        """
        self.status_effects.append(effect)
