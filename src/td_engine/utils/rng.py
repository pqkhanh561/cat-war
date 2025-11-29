"""Deterministic random number generator for reproducible gameplay."""

import random
from typing import Any


class SeededRng:
    """
    Seeded random number generator implementing the IRng protocol.

    Uses Python's random.Random with a fixed seed for deterministic
    behavior. Critical for:
    - Unit testing with reproducible results
    - Replay systems
    - Multiplayer synchronization
    - Debugging non-deterministic issues

    Example:
        >>> rng = SeededRng(42)
        >>> rng.randint(1, 10)
        2
        >>> rng2 = SeededRng(42)
        >>> rng2.randint(1, 10)
        2  # Same seed produces same result
    """

    def __init__(self, seed: int = 42):
        """
        Initialize the RNG with a seed.

        Args:
            seed: Integer seed for reproducibility (default: 42)
        """
        self._random = random.Random(seed)

    def random(self) -> float:
        """
        Return a random float in [0.0, 1.0).

        Returns:
            Random float between 0.0 (inclusive) and 1.0 (exclusive)
        """
        return self._random.random()

    def randint(self, a: int, b: int) -> int:
        """
        Return a random integer N such that a <= N <= b.

        Args:
            a: Minimum value (inclusive)
            b: Maximum value (inclusive)

        Returns:
            Random integer in range [a, b]
        """
        return self._random.randint(a, b)

    def uniform(self, a: float, b: float) -> float:
        """
        Return a random float N such that a <= N <= b.

        Args:
            a: Minimum value
            b: Maximum value

        Returns:
            Random float in range [a, b]
        """
        return self._random.uniform(a, b)

    def choice(self, seq: list) -> Any:
        """
        Choose a random element from a non-empty sequence.

        Args:
            seq: Non-empty sequence to choose from

        Returns:
            Random element from the sequence

        Raises:
            IndexError: If seq is empty
        """
        return self._random.choice(seq)

    def shuffle(self, seq: list) -> None:
        """
        Shuffle list in-place using Fisher-Yates algorithm.

        Args:
            seq: List to shuffle in-place
        """
        self._random.shuffle(seq)
