"""Spatial indexing for efficient target finding."""

from typing import Iterator, Any
from td_engine.core import Vec2


class NaiveSpatialIndex:
    """
    Naive spatial index that linearly checks all entities.
    
    Uses squared distances for performance (avoids sqrt).
    Provides seam for future optimizations (uniform grid, quadtree).
    
    Performance: O(n) per query where n is entity count.
    """

    def __init__(self, entities: list) -> None:
        """
        Initialize spatial index with reference to entities list.
        
        Args:
            entities: List of entities (typically enemies) to index
        """
        self.entities = entities

    def rebuild(self, targets: list) -> None:
        """
        Rebuild the spatial index with new targets.
        
        Args:
            targets: New list of entities to index
        """
        self.entities = targets

    def query_circle(self, center: Vec2, radius: float) -> Iterator[Any]:
        """
        Query all live entities within radius of center.
        
        Uses squared distance for performance (avoids sqrt).
        
        Args:
            center: Center point of query circle
            radius: Radius of query circle
            
        Yields:
            Entities within the circle that are not dead
        """
        radius_squared = radius * radius
        
        for entity in self.entities:
            if hasattr(entity, 'is_dead') and entity.is_dead:
                continue
            
            if hasattr(entity, 'pos'):
                # Use squared distance to avoid sqrt
                dx = entity.pos.x - center.x
                dy = entity.pos.y - center.y
                distance_squared = dx * dx + dy * dy
                if distance_squared <= radius_squared:
                    yield entity
