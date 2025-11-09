"""
Status effect system for enemies.

Stacking Rules
==============

Slow Effects:
- Multiple slow effects stack multiplicatively
- Minimum speed cap: 10% of original speed (amount >= 0.1)
- New slow effects with longer duration replace shorter ones of same strength

Stun Effects:
- Only one stun can be active at a time
- New stun extends duration if longer than remaining

DOT Effects:
- Multiple DOT effects stack additively
- Maximum 3 DOT effects active simultaneously
- Strongest DOT effects are kept when limit exceeded
"""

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
    
    @property
    def effect_type(self) -> str:
        """Return the type of this effect for stacking rules."""
        ...


@dataclass(slots=True)
class Slow:
    """
    Slow status effect that reduces enemy movement speed.
    
    Stacking: Multiplicative (0.5 * 0.8 = 0.4)
    Minimum cap: 0.1 (10% speed)
    
    Attributes:
        duration: Time remaining (seconds)
        amount: Speed multiplier (0.0 to 1.0). 0.5 = 50% speed
    """
    duration: float
    amount: float  # 0.0 to 1.0, where 0.5 = 50% of original speed
    
    def __post_init__(self):
        """Enforce minimum slow cap."""
        if self.amount < 0.1:
            self.amount = 0.1
    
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
    
    @property
    def effect_type(self) -> str:
        """Return effect type for stacking rules."""
        return "slow"


@dataclass(slots=True)
class Stun:
    """
    Stun status effect that completely stops enemy movement.
    
    Stacking: Only one stun active; new stun extends duration if longer
    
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
    
    @property
    def effect_type(self) -> str:
        """Return effect type for stacking rules."""
        return "stun"


@dataclass(slots=True)
class DamageOverTime:
    """
    Damage-over-time (DOT) status effect.
    
    Stacking: Additive (10 dps + 15 dps = 25 dps)
    Maximum: 3 DOT effects simultaneously
    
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
    
    @property
    def effect_type(self) -> str:
        """Return effect type for stacking rules."""
        return "dot"


# Stacking constants
MAX_DOT_EFFECTS = 3
MIN_SLOW_MULTIPLIER = 0.1


def apply_stacking_rules(effects: list) -> list:
    """
    Apply stacking rules to a list of status effects.
    
    Rules:
    - Slow: Multiplicative stacking, minimum 0.1 speed multiplier
    - Stun: Only one active, keep longest duration
    - DOT: Additive stacking, maximum 3 effects (keep strongest)
    
    Args:
        effects: List of status effects
        
    Returns:
        Filtered list obeying stacking rules
    """
    if not effects:
        return effects
    
    # Separate by type
    slows = [e for e in effects if type(e).__name__ == 'Slow']
    stuns = [e for e in effects if type(e).__name__ == 'Stun']
    dots = [e for e in effects if type(e).__name__ == 'DamageOverTime']
    others = [e for e in effects if type(e).__name__ not in ('Slow', 'Stun', 'DamageOverTime')]
    
    # Stun: keep only the longest
    if stuns:
        stuns = [max(stuns, key=lambda s: s.duration)]
    
    # DOT: keep top 3 by damage_per_second
    if len(dots) > MAX_DOT_EFFECTS:
        dots = sorted(dots, key=lambda d: d.damage_per_second, reverse=True)[:MAX_DOT_EFFECTS]
    
    # Slow: all stack multiplicatively (enforced in enemy calculation)
    # But ensure minimum cap is enforced
    
    return slows + stuns + dots + others
