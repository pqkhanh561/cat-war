"""Map system with multi-lane paths and build pads for TD Engine."""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from td_engine.core import Vec2
from td_engine.path import Path as GamePath


@dataclass
class BuildPad:
    """Represents a location where towers can be built."""
    
    id: str  # Unique identifier for this pad
    pos: Vec2  # Position of the pad
    allowed_types: list[str]  # List of tower types that can be built here
    occupied: bool = False  # Whether a tower is currently built here
    tower_id: str | None = None  # ID of tower occupying this pad (if any)
    
    def can_build(self, tower_type: str) -> bool:
        """
        Check if a tower type can be built on this pad.
        
        Args:
            tower_type: Type of tower to check
            
        Returns:
            True if the tower can be built here
        """
        if self.occupied:
            return False
        if not self.allowed_types:  # Empty list means any type allowed
            return True
        return tower_type in self.allowed_types
    
    def occupy(self, tower_id: str) -> None:
        """
        Mark this pad as occupied by a tower.
        
        Args:
            tower_id: ID of the tower occupying this pad
        """
        self.occupied = True
        self.tower_id = tower_id
    
    def vacate(self) -> None:
        """Mark this pad as unoccupied."""
        self.occupied = False
        self.tower_id = None


class Map:
    """
    Game map with multiple lanes (paths) and build pads.
    
    Manages the spatial layout of the game including where enemies walk
    and where towers can be placed.
    """
    
    def __init__(self, name: str, paths: dict[str, GamePath], pads: list[BuildPad]):
        """
        Initialize a map.
        
        Args:
            name: Name of the map
            paths: Dictionary mapping lane names to Path objects
            pads: List of BuildPad objects
        """
        self.name = name
        self.paths = paths
        self.pads = pads
        self._pad_by_id: dict[str, BuildPad] = {pad.id: pad for pad in pads}
    
    @classmethod
    def load(cls, path: str | Path) -> "Map":
        """
        Load a map from a JSON file.
        
        Args:
            path: Path to JSON file
            
        Returns:
            Map instance loaded from file
            
        Example JSON format:
            {
                "name": "map1",
                "lanes": {
                    "center": {"waypoints": [[0, 600], [400, 300], [800, 0]]},
                    "left": {"waypoints": [[0, 500], [300, 200], [800, 0]]}
                },
                "pads": [
                    {"id": "padA", "pos": [100, 250], "allowed": ["archer", "cannon"]}
                ]
            }
        """
        with open(path, 'r') as f:
            data = json.load(f)
        
        name = data.get("name", "unnamed")
        
        # Load lanes (paths)
        paths = {}
        for lane_name, lane_data in data.get("lanes", {}).items():
            waypoints = [Vec2(x, y) for x, y in lane_data["waypoints"]]
            paths[lane_name] = GamePath(waypoints)
        
        # Load build pads
        pads = []
        for pad_data in data.get("pads", []):
            pad = BuildPad(
                id=pad_data["id"],
                pos=Vec2(*pad_data["pos"]),
                allowed_types=pad_data.get("allowed", [])
            )
            pads.append(pad)
        
        return cls(name, paths, pads)
    
    def get_path(self, lane_name: str) -> GamePath | None:
        """
        Get a path by lane name.
        
        Args:
            lane_name: Name of the lane
            
        Returns:
            Path object or None if lane doesn't exist
        """
        return self.paths.get(lane_name)
    
    def get_pad(self, pad_id: str) -> BuildPad | None:
        """
        Get a build pad by ID.
        
        Args:
            pad_id: ID of the pad
            
        Returns:
            BuildPad object or None if pad doesn't exist
        """
        return self._pad_by_id.get(pad_id)
    
    def get_available_pads(self, tower_type: str | None = None) -> list[BuildPad]:
        """
        Get list of pads available for building.
        
        Args:
            tower_type: Optional filter by tower type
            
        Returns:
            List of BuildPad objects that are available
        """
        if tower_type is None:
            return [pad for pad in self.pads if not pad.occupied]
        return [pad for pad in self.pads if pad.can_build(tower_type)]
    
    def get_occupied_pads(self) -> list[BuildPad]:
        """
        Get list of pads that have towers built on them.
        
        Returns:
            List of BuildPad objects that are occupied
        """
        return [pad for pad in self.pads if pad.occupied]
    
    def get_pad_at_position(self, pos: Vec2, tolerance: float = 20.0) -> BuildPad | None:
        """
        Find a build pad near a given position.
        
        Args:
            pos: Position to search near
            tolerance: Maximum distance from pad center
            
        Returns:
            BuildPad object or None if no pad found
        """
        for pad in self.pads:
            if pad.pos.distance_to(pos) <= tolerance:
                return pad
        return None
    
    @property
    def lane_names(self) -> list[str]:
        """Return list of all lane names."""
        return list(self.paths.keys())
    
    @property
    def pad_count(self) -> int:
        """Return total number of build pads."""
        return len(self.pads)
