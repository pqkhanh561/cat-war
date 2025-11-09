"""Math utility functions for TD Engine."""

from td_engine.core import Vec2


def dist2(a: Vec2, b: Vec2) -> float:
    """
    Calculate squared distance between two Vec2 points.
    
    Faster than calculating full distance when you only need comparisons.
    
    Args:
        a: First point
        b: Second point
        
    Returns:
        Squared Euclidean distance between a and b
        
    Example:
        >>> from td_engine.core import Vec2
        >>> from td_engine.utils.math import dist2
        >>> p1 = Vec2(0.0, 0.0)
        >>> p2 = Vec2(3.0, 4.0)
        >>> dist2(p1, p2)
        25.0
    """
    dx = b.x - a.x
    dy = b.y - a.y
    return dx * dx + dy * dy
