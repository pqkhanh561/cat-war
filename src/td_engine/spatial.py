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


class UniformGrid:
    """
    Uniform grid spatial index for O(1) average-case queries.
    
    Divides space into grid cells and only checks entities in nearby cells.
    
    Performance: O(1) average case, O(n) worst case (all entities in one cell).
    Best for: Evenly distributed entities across known world bounds.
    
    Note: This is a simple stub implementation for demonstration.
    Production version would need:
    - Dynamic resizing
    - Better cell size heuristics
    - Handling entities outside world bounds
    """

    def __init__(self, entities: list, world_size: float = 1000.0, cell_size: float = 100.0) -> None:
        """
        Initialize uniform grid spatial index.
        
        Args:
            entities: List of entities to index
            world_size: Size of the world (assumes square world)
            cell_size: Size of each grid cell
        """
        self.world_size = world_size
        self.cell_size = cell_size
        self.grid_width = int(world_size / cell_size) + 1
        self.entities = entities
        self._grid: dict[tuple[int, int], list[Any]] = {}
        self._rebuild()

    def rebuild(self, targets: list) -> None:
        """
        Rebuild the spatial index with new targets.
        
        Args:
            targets: New list of entities to index
        """
        self.entities = targets
        self._rebuild()

    def _rebuild(self) -> None:
        """Internal rebuild - partition entities into grid cells."""
        self._grid = {}
        
        for entity in self.entities:
            if not hasattr(entity, 'pos'):
                continue
            
            cell = self._get_cell(entity.pos)
            if cell not in self._grid:
                self._grid[cell] = []
            self._grid[cell].append(entity)

    def _get_cell(self, pos: Vec2) -> tuple[int, int]:
        """
        Get grid cell coordinates for a position.
        
        Args:
            pos: Position to find cell for
            
        Returns:
            Tuple of (cell_x, cell_y)
        """
        cell_x = int(pos.x / self.cell_size)
        cell_y = int(pos.y / self.cell_size)
        return (cell_x, cell_y)

    def _get_cells_in_radius(self, center: Vec2, radius: float) -> list[tuple[int, int]]:
        """
        Get all grid cells that intersect with query circle.
        
        Returns cells in deterministic order (sorted by x, then y) to ensure
        consistent query results across runs.
        
        Args:
            center: Center of query circle
            radius: Radius of query circle
            
        Returns:
            Sorted list of cell coordinates to check
        """
        cells = []
        
        # Calculate bounding box of the circle
        min_x = int((center.x - radius) / self.cell_size)
        max_x = int((center.x + radius) / self.cell_size)
        min_y = int((center.y - radius) / self.cell_size)
        max_y = int((center.y + radius) / self.cell_size)
        
        # Add all cells in bounding box in deterministic order
        for cell_x in range(min_x, max_x + 1):
            for cell_y in range(min_y, max_y + 1):
                cells.append((cell_x, cell_y))
        
        # Already in sorted order due to nested loops, but explicit for clarity
        return cells

    def query_circle(self, center: Vec2, radius: float) -> Iterator[Any]:
        """
        Query all live entities within radius of center.
        
        Only checks entities in nearby grid cells for O(1) average performance.
        
        Args:
            center: Center point of query circle
            radius: Radius of query circle
            
        Yields:
            Entities within the circle that are not dead
        """
        radius_squared = radius * radius
        cells_to_check = self._get_cells_in_radius(center, radius)
        
        for cell in cells_to_check:
            if cell not in self._grid:
                continue
            
            for entity in self._grid[cell]:
                if hasattr(entity, 'is_dead') and entity.is_dead:
                    continue
                
                if hasattr(entity, 'pos'):
                    # Use squared distance to avoid sqrt
                    dx = entity.pos.x - center.x
                    dy = entity.pos.y - center.y
                    distance_squared = dx * dx + dy * dy
                    if distance_squared <= radius_squared:
                        yield entity
