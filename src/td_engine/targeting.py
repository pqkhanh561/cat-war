"""Targeting strategies for tower AI."""

from typing import Iterator, Any, Optional
from td_engine.core import Vec2


class FirstFound:
    """Pick the first available target in range."""

    def pick(self, origin: Vec2, radius: float, candidates: Iterator[Any]) -> Optional[Any]:
        """
        Pick first candidate.
        
        Args:
            origin: Origin point (tower position)
            radius: Range radius (not used in this strategy)
            candidates: Iterator of potential targets
            
        Returns:
            First candidate or None
        """
        for candidate in candidates:
            return candidate
        return None


class Closest:
    """Pick the closest target in range."""

    def pick(self, origin: Vec2, radius: float, candidates: Iterator[Any]) -> Optional[Any]:
        """
        Pick closest candidate to origin.
        
        Args:
            origin: Origin point (tower position)
            radius: Range radius
            candidates: Iterator of potential targets
            
        Returns:
            Closest candidate or None
        """
        closest = None
        closest_dist = float('inf')
        
        for candidate in candidates:
            if hasattr(candidate, 'pos'):
                dist = origin.distance_to(candidate.pos)
                if dist < closest_dist:
                    closest_dist = dist
                    closest = candidate
        
        return closest
