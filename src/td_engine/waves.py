"""Wave scheduling system for TD Engine."""

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Any

from td_engine.core import IRng


@dataclass
class SpawnEvent:
    """Represents a single spawn event in a wave schedule."""
    
    t: float  # Time in seconds when this event should trigger
    enemy_type: str  # Type of enemy to spawn
    count: int  # Number of enemies to spawn
    spacing: float  # Time between individual spawns in seconds
    lane: str  # Lane/path identifier
    
    @classmethod
    def from_dict(cls, data: dict) -> "SpawnEvent":
        """
        Create a SpawnEvent from a dictionary.
        
        Supports two formats:
        - {"t": 0.0, "spawn": "grunt", "count": 6, "spacing": 0.4, "lane": "center"}
        - {"t": 20.0, "boss": "ogre_king", "lane": "center"}  # count=1, spacing=0
        """
        t = data["t"]
        lane = data.get("lane", "default")
        
        # Check for "boss" format (single enemy)
        if "boss" in data:
            return cls(
                t=t,
                enemy_type=data["boss"],
                count=1,
                spacing=0.0,
                lane=lane
            )
        
        # Regular "spawn" format
        return cls(
            t=t,
            enemy_type=data["spawn"],
            count=data.get("count", 1),
            spacing=data.get("spacing", 0.0),
            lane=lane
        )


class WaveScheduler:
    """
    Manages timed enemy spawning from JSON wave schedules.
    
    Emits versioned spawn events that can be consumed by game logic.
    Uses deterministic timing and RNG for reproducible gameplay.
    """
    
    def __init__(self, schedule: list[SpawnEvent], rng: IRng):
        """
        Initialize the wave scheduler.
        
        Args:
            schedule: List of SpawnEvent objects sorted by time
            rng: Random number generator for deterministic spawning
        """
        self.events = sorted(schedule, key=lambda e: e.t)
        self.rng = rng
        self.next_index = 0
        self.elapsed = 0.0
        self.spawn_callback: Callable[[dict], None] | None = None
        self.spawn_counter = 0
        # Track which spawns have been emitted for each event
        self.spawned_indices: dict[int, set[int]] = {}
        
    @classmethod
    def load_from_json(cls, path: str | Path, rng: IRng) -> "WaveScheduler":
        """
        Load a wave schedule from a JSON file.
        
        Args:
            path: Path to JSON file containing wave schedule
            rng: Random number generator
            
        Returns:
            WaveScheduler instance loaded from file
            
        Example JSON format:
            [
                {"t": 0.0, "spawn": "grunt", "count": 6, "spacing": 0.4, "lane": "center"},
                {"t": 8.0, "spawn": "runner", "count": 10, "spacing": 0.2, "lane": "left"},
                {"t": 20.0, "boss": "ogre_king", "lane": "center"}
            ]
        """
        with open(path, 'r') as f:
            data = json.load(f)
        
        events = [SpawnEvent.from_dict(item) for item in data]
        return cls(events, rng)
    
    def start(self, seed: int, on_spawn: Callable[[dict], None]) -> None:
        """
        Start the wave scheduler.
        
        Args:
            seed: Random seed for deterministic behavior
            on_spawn: Callback function that receives spawn event payloads
        """
        self.spawn_callback = on_spawn
        self.spawn_counter = 0
        self.next_index = 0
        self.elapsed = 0.0
    
    def update(self, dt: float) -> None:
        """
        Update the scheduler and emit spawn events.
        
        Args:
            dt: Time elapsed since last update in seconds
        """
        if self.spawn_callback is None:
            return
        
        self.elapsed += dt
        
        # Process all events that should have triggered by now
        while self.next_index < len(self.events):
            event = self.events[self.next_index]
            event_idx = self.next_index
            
            # Initialize tracking for this event if needed
            if event_idx not in self.spawned_indices:
                self.spawned_indices[event_idx] = set()
            
            # Calculate the last spawn time for this event
            last_spawn_time = event.t + ((event.count - 1) * event.spacing)
            
            # Spawn any enemies whose time has come
            spawned_this_update = False
            for i in range(event.count):
                spawn_time = event.t + (i * event.spacing)
                if spawn_time <= self.elapsed and i not in self.spawned_indices[event_idx]:
                    payload = self._create_spawn_payload(event, i)
                    self.spawn_callback(payload)
                    self.spawned_indices[event_idx].add(i)
                    spawned_this_update = True
            
            # If all spawns for this event are complete, move to next event
            if last_spawn_time <= self.elapsed and len(self.spawned_indices[event_idx]) == event.count:
                self.next_index += 1
            elif not spawned_this_update:
                # No spawns happened and not all complete, wait for next update
                break
    
    def _create_spawn_payload(self, event: SpawnEvent, spawn_index: int) -> dict[str, Any]:
        """
        Create a versioned spawn event payload.
        
        Args:
            event: The spawn event definition
            spawn_index: Index of this spawn within the event's count
            
        Returns:
            Event payload dictionary with versioned format
        """
        self.spawn_counter += 1
        
        return {
            "topic": "wave.spawn.v1",
            "version": "1.0.0",
            "timestamp": int(time.time() * 1000),
            "seed": self.rng.randint(0, 999999),
            "data": {
                "type": event.enemy_type,
                "lane": event.lane,
                "spawn_id": f"S{self.spawn_counter}",
                "event_index": spawn_index
            }
        }
    
    @property
    def is_complete(self) -> bool:
        """Return True if all wave events have been processed."""
        return self.next_index >= len(self.events)
    
    @property
    def progress(self) -> float:
        """Return progress through the wave schedule (0.0 to 1.0)."""
        if not self.events:
            return 1.0
        return min(1.0, self.next_index / len(self.events))
