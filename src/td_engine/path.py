"""Path and pathfinding utilities."""

from dataclasses import dataclass
from td_engine.core import Vec2


@dataclass
class Path:
    """
    A path consisting of waypoints.
    
    Tracks progress along the path (0.0 to 1.0).
    """
    waypoints: list[Vec2]
    
    def __post_init__(self):
        """Calculate total path length."""
        self._total_length = 0.0
        self._segment_lengths: list[float] = []
        
        for i in range(len(self.waypoints) - 1):
            length = self.waypoints[i].distance_to(self.waypoints[i + 1])
            self._segment_lengths.append(length)
            self._total_length += length
    
    @property
    def total_length(self) -> float:
        """Total length of the path."""
        return self._total_length
    
    def sample(self, t: float) -> Vec2:
        """
        Sample a position along the path.
        
        Args:
            t: Parameter from 0.0 (start) to 1.0 (end)
            
        Returns:
            Position at parameter t
        """
        if t <= 0:
            return self.waypoints[0]
        if t >= 1:
            return self.waypoints[-1]
        
        target_distance = t * self._total_length
        accumulated = 0.0
        
        for i, seg_len in enumerate(self._segment_lengths):
            if accumulated + seg_len >= target_distance:
                # Position is in this segment
                segment_t = (target_distance - accumulated) / seg_len if seg_len > 0 else 0
                start = self.waypoints[i]
                end = self.waypoints[i + 1]
                return Vec2(
                    start.x + (end.x - start.x) * segment_t,
                    start.y + (end.y - start.y) * segment_t
                )
            accumulated += seg_len
        
        return self.waypoints[-1]
    
    def next_waypoint(self, current_index: int) -> tuple[Vec2 | None, int]:
        """
        Get the next waypoint after current_index.
        
        Args:
            current_index: Current waypoint index
            
        Returns:
            Tuple of (next waypoint or None, next index)
        """
        next_idx = current_index + 1
        if next_idx < len(self.waypoints):
            return self.waypoints[next_idx], next_idx
        return None, next_idx
    
    def distance_along(self, waypoint_index: int, position: Vec2) -> float:
        """
        Calculate the absolute distance along the path to a given position.
        
        This is useful for comparing enemy progress using absolute distances
        rather than normalized progress (0.0-1.0), avoiding tie/flakiness issues.
        
        Args:
            waypoint_index: Current waypoint index the entity is heading toward
            position: Current position
            
        Returns:
            Absolute distance from path start to the position (in world units)
        """
        if waypoint_index == 0:
            # Before first waypoint or at very start
            if len(self.waypoints) > 0:
                return self.waypoints[0].distance_to(position)
            return 0.0
        
        # Sum up distances to all waypoints before the current target waypoint
        distance = 0.0
        for i in range(min(waypoint_index - 1, len(self._segment_lengths))):
            distance += self._segment_lengths[i]
        
        # Add distance from the waypoint BEFORE the target to current position
        if waypoint_index > 0 and waypoint_index <= len(self.waypoints):
            prev_waypoint = self.waypoints[waypoint_index - 1]
            distance += prev_waypoint.distance_to(position)
        
        return distance
    
    def __len__(self) -> int:
        """Return number of waypoints."""
        return len(self.waypoints)
