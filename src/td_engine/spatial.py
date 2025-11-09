"""Spatial indexing for efficient target finding."""

from typing import Iterator, Any
from td_engine.core import Vec2


class NaiveSpatialIndex:
    """
    Naive spatial index that linearly checks all entities.
    
    Provides seam for future performance optimizations
    (e.g., uniform grid, quadtree).
    """

    def __init__(self, entities: list) -> None:
        """
        Initialize spatial index with reference to entities list.
        
        Args:
            entities: List of entities (typically enemies) to index
        """
        self.entities = entities

    def query_circle(self, center: Vec2, radius: float) -> Iterator[Any]:
        """
        Query all live entities within radius of center.
        
        Args:
            center: Center point of query circle
            radius: Radius of query circle
            
        Yields:
            Entities within the circle that are not dead
        """
        for entity in self.entities:
            if hasattr(entity, 'is_dead') and entity.is_dead:
                continue
            
            if hasattr(entity, 'pos'):
                distance = center.distance_to(entity.pos)
                if distance <= radius:
                    yield entity
