"""Core types and interfaces for the TD engine."""

from dataclasses import dataclass
from typing import Protocol, Iterator, Any
import math


@dataclass(slots=True)
class Vec2:
    """2D vector with basic operations."""
    x: float
    y: float

    def add(self, dx: float, dy: float) -> "Vec2":
        """Return a new Vec2 offset by (dx, dy)."""
        return Vec2(self.x + dx, self.y + dy)

    def distance_to(self, other: "Vec2") -> float:
        """Calculate Euclidean distance to another Vec2."""
        dx = other.x - self.x
        dy = other.y - self.y
        return math.sqrt(dx * dx + dy * dy)

    def direction_to(self, other: "Vec2") -> "Vec2":
        """Return a normalized direction vector toward another Vec2."""
        dx = other.x - self.x
        dy = other.y - self.y
        dist = math.sqrt(dx * dx + dy * dy)
        if dist < 1e-9:
            return Vec2(0.0, 0.0)
        return Vec2(dx / dist, dy / dist)

    def __add__(self, other: "Vec2") -> "Vec2":
        """Vector addition."""
        return Vec2(self.x + other.x, self.y + other.y)

    def __sub__(self, other: "Vec2") -> "Vec2":
        """Vector subtraction."""
        return Vec2(self.x - other.x, self.y - other.y)

    def __mul__(self, scalar: float) -> "Vec2":
        """Scalar multiplication."""
        return Vec2(self.x * scalar, self.y * scalar)


class IUpdatable(Protocol):
    """Protocol for objects that can be updated each tick."""
    
    def update(self, dt: float) -> None:
        """Update the object's state given elapsed time dt."""
        ...


class IDamageable(Protocol):
    """Protocol for objects that can take damage."""
    
    def apply_damage(self, amount: float, kind: str = "physical") -> None:
        """Apply damage to this object."""
        ...

    @property
    def is_dead(self) -> bool:
        """Return True if this object is dead/destroyed."""
        ...


class ITargetable(Protocol):
    """Protocol for entities that can be targeted by towers."""
    
    @property
    def pos(self) -> Vec2:
        """Position of the targetable entity."""
        ...
    
    def apply_damage(self, amount: float, kind: str = "physical") -> None:
        """Apply damage to this targetable."""
        ...
    
    @property
    def is_dead(self) -> bool:
        """Return True if this targetable is dead."""
        ...


class ISpatialIndex(Protocol):
    """Protocol for spatial indexing structures."""
    
    def query_circle(self, center: Vec2, radius: float) -> Iterator[Any]:
        """
        Query entities within a circular region.
        
        Args:
            center: Center point of query circle
            radius: Radius of query circle
            
        Returns:
            Iterator of entities within the circle
        """
        ...
    
    def rebuild(self, targets: list) -> None:
        """
        Rebuild the spatial index with new targets.
        
        Args:
            targets: New list of entities to index
        """
        ...


class IProjectileFactory(Protocol):
    """Protocol for projectile factories."""
    
    def spawn(self, origin: Vec2, target: Any, damage: float, **kwargs) -> Any:
        """
        Spawn a projectile.
        
        Args:
            origin: Starting position
            target: Target entity
            damage: Damage to deal
            **kwargs: Additional parameters
            
        Returns:
            Created projectile
        """
        ...


class IRng(Protocol):
    """Protocol for random number generators."""
    
    def random(self) -> float:
        """Return a random float in [0.0, 1.0)."""
        ...
    
    def randint(self, a: int, b: int) -> int:
        """Return a random integer N such that a <= N <= b."""
        ...
    
    def choice(self, seq: list) -> Any:
        """Choose a random element from a non-empty sequence."""
        ...
    
    def shuffle(self, seq: list) -> None:
        """Shuffle list in-place."""
        ...


class IDynamic(Protocol):
    """Protocol for dynamic entities that move and collide."""
    
    @property
    def pos(self) -> Vec2:
        """Current position of the dynamic entity."""
        ...
    
    @property
    def vel(self) -> Vec2:
        """Current velocity of the dynamic entity."""
        ...
    
    def update(self, dt: float) -> None:
        """Update the entity's state given elapsed time dt."""
        ...
