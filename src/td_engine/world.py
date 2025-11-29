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

    def __init__(self, bus: EventBus, lives: int = 20) -> None:
        """
        Initialize the game model.

        Args:
            bus: Event bus for pub-sub communication
            lives: Starting number of lives (default 20)
        """
        self.bus = bus
        self.enemies: list = []
        self.towers: list = []
        self.dynamics: list = []
        self.lives = lives
        self.max_lives = lives
        self.game_over = False
        self.map = None  # Map instance with lanes and build pads
        self.wallet = None  # Wallet instance for gold management
        self.elapsed_time = 0.0  # Track deterministic game time

    def add_dynamic(self, obj: IDynamic) -> None:
        """
        Add a dynamic object (e.g., projectile).
        
        Args:
            obj: Dynamic object to add
        """
        self.dynamics.append(obj)
    
    def execute_command(self, command: "Command") -> dict:
        """
        Execute a command on the game model.
        
        Args:
            command: Command to execute (BuildTowerCommand, UpgradeTowerCommand, etc.)
            
        Returns:
            Result dictionary with success status and data
        """
        return command.execute(self)
    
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

    def on_enemy_leaked(self, enemy) -> None:
        """
        Handle an enemy reaching the end of the path.
        
        Args:
            enemy: The enemy that leaked
        """
        self.lives -= 1
        
        # Emit enemy.leaked.v1 event
        from td_engine.events import create_event_payload

        payload = {
            "topic": "enemy.leaked.v1",
            "version": "1.0.0",
            "timestamp": self.elapsed_time,  # Use deterministic game time
            "seed": getattr(self, 'seed', None),
            "data": {
                "enemy_id": getattr(enemy, 'id', id(enemy)),
                "type": getattr(enemy, 'type', 'unknown'),
                "lane": getattr(enemy, 'lane', 'default'),
                "lives_left": self.lives
            }
        }
        self.bus.emit("enemy.leaked.v1", payload)

        # Check for game over
        if self.lives <= 0 and not self.game_over:
            self.game_over = True
            game_over_payload = {
                "topic": "game.over.v1",
                "version": "1.0.0",
                "timestamp": self.elapsed_time,  # Use deterministic game time
                "seed": getattr(self, 'seed', None),
                "data": {
                    "reason": "lives_depleted",
                    "score": getattr(self, 'score', 0)
                }
            }
            self.bus.emit("game.over.v1", game_over_payload)
    
    def update(self, dt: float) -> None:
        """
        Update all entities and clean up dead/done items.

        Args:
            dt: Time delta in seconds
        """
        # Don't update if game is over
        if self.game_over:
            return

        # Track elapsed game time (deterministic)
        self.elapsed_time += dt

        # Update enemies
        for enemy in self.enemies:
            enemy.update(dt)
        
        # Check for leaked enemies before cleanup
        leaked = [e for e in self.enemies if not e.is_dead and e.reached_end()]
        for enemy in leaked:
            self.on_enemy_leaked(enemy)
        
        # Clean up dead enemies and leaked enemies
        self.enemies = [e for e in self.enemies if not e.is_dead and not e.reached_end()]
        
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
