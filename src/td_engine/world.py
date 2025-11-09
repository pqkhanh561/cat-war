"""Game world and model management."""

from typing import Protocol
from td_engine.events import EventBus
from td_engine.core import Vec2


class IUpdatable(Protocol):
    """Protocol for objects that can be updated."""
    def update(self, dt: float) -> None:
        ...


class IDynamic(IUpdatable, Protocol):
    """
    Protocol for dynamic objects that can be removed.
    
    Inherits update(dt) from IUpdatable and adds done property.
    """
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
    
    def spawn_projectile(self, projectile: IDynamic, tower_pos: Vec2 | None = None, 
                        target_pos: Vec2 | None = None, metadata: dict | None = None) -> None:
        """
        Centralized seam for spawning projectiles with optional telemetry.
        
        This method provides a single point for:
        - Adding projectiles to the simulation
        - Emitting spawn events for telemetry/replay
        - Tracking projectile creation for debugging
        
        Args:
            projectile: The projectile instance to add
            tower_pos: Optional position of the tower that spawned it
            target_pos: Optional target position
            metadata: Optional metadata dict for telemetry (damage, type, etc.)
        
        Example:
            world.spawn_projectile(
                projectile,
                tower_pos=tower.pos,
                target_pos=target.pos,
                metadata={"damage": 10, "type": "straight"}
            )
        """
        # Add to simulation
        self.add_dynamic(projectile)
        
        # Optional: emit event for telemetry
        # (Disabled by default to avoid overhead unless explicitly subscribed)
        # Uncomment the following to enable spawn tracking:
        # 
        # from td_engine.events import create_event_payload, TOPIC_TOWER_SPAWN_PROJECTILE
        # if tower_pos is not None and target_pos is not None:
        #     payload = create_event_payload(
        #         {
        #             "tower_pos": tower_pos,
        #             "target_pos": target_pos,
        #             "projectile": projectile,
        #             "metadata": metadata or {}
        #         },
        #         timestamp=getattr(self, 'time', None),
        #         seed=getattr(self, 'seed', None)
        #     )
        #     self.bus.emit(TOPIC_TOWER_SPAWN_PROJECTILE, payload)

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
