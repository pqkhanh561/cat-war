"""Game world and model management."""

from typing import Protocol
from td_engine.events import EventBus


class IUpdatable(Protocol):
    """Protocol for objects that can be updated."""
    def update(self, dt: float) -> None:
        ...


class IDynamic(Protocol):
    """Protocol for dynamic objects that can be removed."""
    def update(self, dt: float) -> None:
        ...
    
    @property
    def done(self) -> bool:
        """Return True if this dynamic should be removed."""
        ...


class GameModel:
    """
    Headless game simulation model.
    
    Manages enemies, towers, and dynamic entities (projectiles).
    Updates all entities and cleans up dead/done items.
    """

    def __init__(self, bus: EventBus) -> None:
        """
        Initialize the game model.
        
        Args:
            bus: Event bus for pub-sub communication
        """
        self.bus = bus
        self.enemies: list = []
        self.towers: list = []
        self.dynamics: list = []

    def add_dynamic(self, obj: IDynamic) -> None:
        """
        Add a dynamic object (e.g., projectile).
        
        Args:
            obj: Dynamic object to add
        """
        self.dynamics.append(obj)

    def update(self, dt: float) -> None:
        """
        Update all entities and clean up dead/done items.
        
        Args:
            dt: Time delta in seconds
        """
        # Update enemies
        for enemy in self.enemies:
            enemy.update(dt)
        
        # Clean up dead enemies
        self.enemies = [e for e in self.enemies if not e.is_dead]
        
        # Update spatial indices (after enemy cleanup)
        # Note: Towers hold references to spatial indices and should rebuild them
        for tower in self.towers:
            if hasattr(tower.space, 'rebuild'):
                tower.space.rebuild(self.enemies)
        
        # Update towers (after spatial index rebuild)
        for tower in self.towers:
            tower.update(dt)
        
        # Update dynamics
        for dynamic in self.dynamics:
            dynamic.update(dt)
        
        # Clean up done dynamics
        self.dynamics = [d for d in self.dynamics if not d.done]
