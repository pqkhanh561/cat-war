"""Spells and abilities system for player-activated effects."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

from td_engine.core import Vec2, ITargetable
from td_engine.events import EventBus
from td_engine.utils import Cooldown


class Ability(ABC):
    """
    Base class for player-activated abilities/spells.

    Abilities have cooldowns, cost resources, and emit events when cast.
    """

    def __init__(
        self,
        ability_id: str,
        name: str,
        cooldown: float,
        cost: int = 0
    ):
        """
        Initialize an ability.

        Args:
            ability_id: Unique identifier
            name: Display name
            cooldown: Cooldown time in seconds
            cost: Gold/mana cost
        """
        self.id = ability_id
        self.name = name
        self.cooldown = cooldown
        self.cost = cost
        self._cooldown_timer = Cooldown()

    def is_ready(self) -> bool:
        """Check if ability is ready to use."""
        return self._cooldown_timer.is_ready

    def get_cooldown_remaining(self) -> float:
        """Get remaining cooldown time."""
        return self._cooldown_timer.remaining

    def update(self, dt: float) -> None:
        """Update cooldown timer."""
        self._cooldown_timer.update(dt)
    
    @abstractmethod
    def activate(
        self,
        world: Any,
        origin: Vec2,
        bus: EventBus,
        seed: int,
        **kwargs
    ) -> bool:
        """
        Activate the ability.
        
        Args:
            world: GameModel instance
            origin: Target position/origin point
            bus: Event bus for emitting events
            seed: Random seed for determinism
            **kwargs: Additional parameters
            
        Returns:
            True if ability was activated successfully
        """
        ...
    
    def _start_cooldown(self) -> None:
        """Start the cooldown timer."""
        self._cooldown_timer.start(self.cooldown)
    
    def _emit_cast_event(
        self,
        bus: EventBus,
        origin: Vec2,
        seed: int,
        game_time: float,
        **data
    ) -> None:
        """
        Emit a spell.cast.v1 event.

        Args:
            bus: Event bus
            origin: Cast origin position
            seed: Random seed
            game_time: Deterministic game time (from world.elapsed_time)
            **data: Additional event data
        """
        payload = {
            "topic": "spell.cast.v1",
            "version": "1.0.0",
            "timestamp": game_time,
            "seed": seed,
            "data": {
                "spell": self.id,
                "origin": {"x": origin.x, "y": origin.y},
                **data
            }
        }
        bus.emit(topic="spell.cast.v1", payload=payload)


class MeteorStrike(Ability):
    """
    Area-of-effect damage spell that strikes a target location.
    
    Deals damage to all enemies within the blast radius.
    """
    
    def __init__(
        self,
        damage: float = 100.0,
        radius: float = 80.0,
        cooldown: float = 20.0,
        cost: int = 50
    ):
        """
        Initialize meteor strike ability.
        
        Args:
            damage: Base damage
            radius: Blast radius
            cooldown: Cooldown time in seconds
            cost: Gold cost
        """
        super().__init__(
            ability_id="meteor_strike",
            name="Meteor Strike",
            cooldown=cooldown,
            cost=cost
        )
        self.damage = damage
        self.radius = radius
    
    def activate(
        self,
        world: Any,
        origin: Vec2,
        bus: EventBus,
        seed: int,
        **kwargs
    ) -> bool:
        """
        Cast meteor strike at target location.
        
        Damages all enemies within radius.
        """
        if not self.is_ready():
            return False
        
        # Find enemies in blast radius
        enemies_hit = []
        damage_dealt = 0.0
        
        for enemy in world.enemies:
            if enemy.is_dead:
                continue
            
            distance_sq = (
                (enemy.pos.x - origin.x) ** 2 +
                (enemy.pos.y - origin.y) ** 2
            )
            
            if distance_sq <= self.radius ** 2:
                enemy.apply_damage(self.damage, "magical")
                enemies_hit.append(enemy)
                damage_dealt += self.damage
        
        # Emit event
        self._emit_cast_event(
            bus=bus,
            origin=origin,
            seed=seed,
            game_time=world.elapsed_time,
            enemies_hit=len(enemies_hit),
            damage_dealt=damage_dealt,
            radius=self.radius
        )
        
        # Start cooldown
        self._start_cooldown()
        
        return True


class ArrowVolley(Ability):
    """
    Multi-target attack that damages multiple enemies.
    
    Fires arrows at up to N enemies, dealing damage to each.
    """
    
    def __init__(
        self,
        damage: float = 30.0,
        max_targets: int = 5,
        range_radius: float = 200.0,
        cooldown: float = 15.0,
        cost: int = 30
    ):
        """
        Initialize arrow volley ability.
        
        Args:
            damage: Damage per arrow
            max_targets: Maximum number of targets
            range_radius: Maximum range from origin
            cooldown: Cooldown time in seconds
            cost: Gold cost
        """
        super().__init__(
            ability_id="arrow_volley",
            name="Arrow Volley",
            cooldown=cooldown,
            cost=cost
        )
        self.damage = damage
        self.max_targets = max_targets
        self.range_radius = range_radius
    
    def activate(
        self,
        world: Any,
        origin: Vec2,
        bus: EventBus,
        seed: int,
        **kwargs
    ) -> bool:
        """
        Cast arrow volley from origin position.
        
        Targets up to max_targets enemies within range.
        """
        if not self.is_ready():
            return False
        
        # Find enemies in range
        enemies_in_range = []
        for enemy in world.enemies:
            if enemy.is_dead:
                continue
            
            distance_sq = (
                (enemy.pos.x - origin.x) ** 2 +
                (enemy.pos.y - origin.y) ** 2
            )
            
            if distance_sq <= self.range_radius ** 2:
                enemies_in_range.append(enemy)
        
        # Sort by distance (closest first) for determinism
        enemies_in_range.sort(
            key=lambda e: (
                (e.pos.x - origin.x) ** 2 +
                (e.pos.y - origin.y) ** 2
            )
        )
        
        # Target up to max_targets enemies
        targets = enemies_in_range[:self.max_targets]
        damage_dealt = 0.0
        
        for enemy in targets:
            enemy.apply_damage(self.damage, "physical")
            damage_dealt += self.damage
        
        # Emit event
        self._emit_cast_event(
            bus=bus,
            origin=origin,
            seed=seed,
            game_time=world.elapsed_time,
            enemies_hit=len(targets),
            damage_dealt=damage_dealt,
            max_targets=self.max_targets,
            range_radius=self.range_radius
        )
        
        # Start cooldown
        self._start_cooldown()
        
        return True


class Reinforce(Ability):
    """
    Buff ability that temporarily increases tower damage.
    
    Boosts all towers within range for a duration.
    """
    
    def __init__(
        self,
        damage_multiplier: float = 1.5,
        duration: float = 10.0,
        radius: float = 150.0,
        cooldown: float = 30.0,
        cost: int = 40
    ):
        """
        Initialize reinforce ability.
        
        Args:
            damage_multiplier: Damage multiplier (1.5 = +50%)
            duration: Buff duration in seconds
            radius: Effect radius
            cooldown: Cooldown time in seconds
            cost: Gold cost
        """
        super().__init__(
            ability_id="reinforce",
            name="Reinforce",
            cooldown=cooldown,
            cost=cost
        )
        self.damage_multiplier = damage_multiplier
        self.duration = duration
        self.radius = radius
    
    def activate(
        self,
        world: Any,
        origin: Vec2,
        bus: EventBus,
        seed: int,
        **kwargs
    ) -> bool:
        """
        Cast reinforce at target location.
        
        Note: Actual buff application would require a status effect system.
        This implementation just emits the event and marks towers as affected.
        """
        if not self.is_ready():
            return False
        
        # Find towers in range
        towers_affected = []
        
        for tower in world.towers:
            distance_sq = (
                (tower.pos.x - origin.x) ** 2 +
                (tower.pos.y - origin.y) ** 2
            )
            
            if distance_sq <= self.radius ** 2:
                towers_affected.append(tower)
                # Note: Actual buff application would happen here
                # For now, just count affected towers
        
        # Emit event
        self._emit_cast_event(
            bus=bus,
            origin=origin,
            seed=seed,
            game_time=world.elapsed_time,
            towers_affected=len(towers_affected),
            damage_multiplier=self.damage_multiplier,
            duration=self.duration,
            radius=self.radius
        )
        
        # Start cooldown
        self._start_cooldown()
        
        return True


class AbilityManager:
    """
    Manager for player abilities with cooldown tracking.
    
    Handles ability activation, cooldown updates, and event emission.
    """
    
    def __init__(self, bus: EventBus):
        """
        Initialize ability manager.
        
        Args:
            bus: Event bus for emitting spell cast events
        """
        self.bus = bus
        self.abilities: dict[str, Ability] = {}
        self._seed = 0
    
    def register_ability(self, ability: Ability) -> None:
        """
        Register an ability.
        
        Args:
            ability: Ability to register
        """
        self.abilities[ability.id] = ability
    
    def get_ability(self, ability_id: str) -> Ability | None:
        """
        Get an ability by ID.
        
        Args:
            ability_id: Ability ID
            
        Returns:
            Ability or None if not found
        """
        return self.abilities.get(ability_id)
    
    def cast(
        self,
        ability_id: str,
        world: Any,
        origin: Vec2,
        seed: int,
        **kwargs
    ) -> bool:
        """
        Cast an ability.
        
        Args:
            ability_id: ID of ability to cast
            world: GameModel instance
            origin: Target position
            seed: Random seed for determinism
            **kwargs: Additional parameters
            
        Returns:
            True if ability was cast successfully
        """
        ability = self.abilities.get(ability_id)
        if ability is None:
            return False
        
        return ability.activate(
            world=world,
            origin=origin,
            bus=self.bus,
            seed=seed,
            **kwargs
        )
    
    def update(self, dt: float) -> None:
        """
        Update all ability cooldowns.
        
        Args:
            dt: Time delta in seconds
        """
        for ability in self.abilities.values():
            ability.update(dt)
    
    def get_all_abilities(self) -> list[Ability]:
        """Get list of all registered abilities."""
        return list(self.abilities.values())
