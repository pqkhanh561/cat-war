"""Status effect system for enemies."""

from dataclasses import dataclass
from typing import Protocol


class IStatusEffect(Protocol):
    """Protocol for status effects that can be applied to enemies."""
    
    def update(self, dt: float) -> None:
        """Update the status effect (e.g., countdown timer)."""
        ...
    
    def apply_to_enemy(self, enemy: 'Enemy') -> None:
        """Apply this effect's modifiers to the enemy."""
        ...
    
    @property
    def is_expired(self) -> bool:
        """Check if this effect should be removed."""
        ...


@dataclass(slots=True)
class Slow:
    """
    Slow status effect that reduces enemy movement speed.
    
    Attributes:
        duration: Time remaining (seconds)
        amount: Speed multiplier (0.0 to 1.0). 0.5 = 50% speed
    """
    duration: float
    amount: float  # 0.0 to 1.0, where 0.5 = 50% of original speed
    
    def update(self, dt: float) -> None:
        """Countdown the duration."""
        self.duration -= dt
    
    def apply_to_enemy(self, enemy) -> None:
        """
        Apply slow effect to enemy speed.
        
        Note: This assumes enemy has a base_speed attribute.
        The enemy's update() should apply status effects before moving.
        """
        # This is applied multiplicatively each frame
        # The enemy should handle the actual speed modification
        pass
    
    @property
    def is_expired(self) -> bool:
        """Check if slow has expired."""
        return self.duration <= 0.0


@dataclass(slots=True)
class Stun:
    """
    Stun status effect that completely stops enemy movement.
    
    Attributes:
        duration: Time remaining (seconds)
    """
    duration: float
    
    def update(self, dt: float) -> None:
        """Countdown the duration."""
        self.duration -= dt
    
    def apply_to_enemy(self, enemy) -> None:
        """Stun prevents all movement."""
        pass
    
    @property
    def is_expired(self) -> bool:
        """Check if stun has expired."""
        return self.duration <= 0.0


@dataclass(slots=True)
class DamageOverTime:
    """
    Damage-over-time (DOT) status effect.
    
    Attributes:
        duration: Time remaining (seconds)
        damage_per_second: Damage to apply each second
        _accumulated: Internal accumulator for partial damage
    """
    duration: float
    damage_per_second: float
    _accumulated: float = 0.0
    
    def update(self, dt: float) -> None:
        """Countdown the duration."""
        self.duration -= dt
    
    def apply_to_enemy(self, enemy) -> None:
        """
        Apply damage over time.
        
        Note: This should be called during enemy.update()
        """
        pass
    
    @property
    def is_expired(self) -> bool:
        """Check if DOT has expired."""
        return self.duration <= 0.0
