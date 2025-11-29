"""
Cooldown timer utility for abilities, towers, and other time-gated actions.

This module provides a reusable cooldown mechanism to eliminate duplication
across tower.py, abilities.py, and hero.py.
"""

from dataclasses import dataclass


@dataclass(slots=True)
class Cooldown:
    """
    Reusable cooldown timer for abilities, attacks, and other time-gated actions.

    This class eliminates duplication of cooldown logic that was previously
    scattered across tower.py, abilities.py, and hero.py.

    Usage:
        >>> cd = Cooldown()
        >>> cd.start(2.0)  # Start 2-second cooldown
        >>> cd.is_ready
        False
        >>> cd.update(1.0)  # 1 second passes
        >>> cd.is_ready
        False
        >>> cd.update(1.0)  # Another second passes
        >>> cd.is_ready
        True
    """

    remaining: float = 0.0

    def update(self, dt: float) -> None:
        """
        Update the cooldown timer.

        Args:
            dt: Time delta in seconds
        """
        if self.remaining > 0:
            self.remaining = max(0.0, self.remaining - dt)

    @property
    def is_ready(self) -> bool:
        """Check if the cooldown has finished."""
        return self.remaining <= 0.0

    def start(self, duration: float) -> None:
        """
        Start a new cooldown.

        Args:
            duration: Cooldown duration in seconds
        """
        self.remaining = duration

    def reset(self) -> None:
        """Reset the cooldown to ready state."""
        self.remaining = 0.0

    @property
    def progress(self) -> float:
        """
        Get cooldown progress from 0.0 (just started) to 1.0 (ready).

        Returns:
            Progress as a float between 0.0 and 1.0
        """
        # This would require tracking the original duration
        # For now, just return binary state
        return 1.0 if self.is_ready else 0.0
