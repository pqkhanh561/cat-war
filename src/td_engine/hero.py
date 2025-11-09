"""Hero system with XP, levels, and abilities."""

import time
from dataclasses import dataclass, field
from typing import Any, Callable

from td_engine.core import Vec2, IUpdatable, ITargetable


@dataclass
class Ability:
    """Represents a hero ability."""
    
    id: str  # Unique identifier
    name: str  # Display name
    cooldown: float  # Cooldown time in seconds
    mana_cost: int = 0  # Mana cost (if using mana system)
    
    # Current cooldown timer
    _cooldown_remaining: float = field(default=0.0, init=False, repr=False)
    
    def is_ready(self) -> bool:
        """Check if ability is ready to use."""
        return self._cooldown_remaining <= 0
    
    def use(self) -> bool:
        """
        Attempt to use the ability.
        
        Returns:
            True if ability was used successfully
        """
        if not self.is_ready():
            return False
        
        self._cooldown_remaining = self.cooldown
        return True
    
    def update(self, dt: float) -> None:
        """Update cooldown timer."""
        if self._cooldown_remaining > 0:
            self._cooldown_remaining -= dt
            if self._cooldown_remaining < 0:
                self._cooldown_remaining = 0


class Hero(IUpdatable, ITargetable):
    """
    Controllable hero unit with XP, levels, and abilities.
    
    Heroes can be moved by the player, gain XP from enemy kills,
    level up, and use special abilities.
    """
    
    def __init__(
        self,
        pos: Vec2,
        hp: float,
        max_hp: float,
        speed: float = 100.0,
        abilities: list[Ability] | None = None
    ):
        """
        Initialize a hero.
        
        Args:
            pos: Starting position
            hp: Current HP
            max_hp: Maximum HP
            speed: Movement speed
            abilities: List of abilities (default empty)
        """
        self._pos = pos
        self.hp = hp
        self.max_hp = max_hp
        self.speed = speed
        self.abilities = abilities or []
        
        # XP and leveling
        self.xp = 0
        self.level = 1
        self.xp_for_next_level = 100  # XP needed for level 2
        
        # Movement
        self.target_pos: Vec2 | None = None
        self.velocity = Vec2(0.0, 0.0)
        
        # State
        self._dead = False
        
        # Ability lookup
        self._ability_map = {ability.id: ability for ability in self.abilities}
    
    @property
    def pos(self) -> Vec2:
        """Return hero position (ITargetable requirement)."""
        return self._pos
    
    @property
    def is_dead(self) -> bool:
        """Return True if hero is dead."""
        return self._dead or self.hp <= 0
    
    def apply_damage(self, amount: float, kind: str = "physical") -> None:
        """
        Apply damage to the hero.
        
        Args:
            amount: Damage amount
            kind: Damage type (physical, magical, etc.)
        """
        self.hp -= amount
        if self.hp <= 0:
            self.hp = 0
            self._dead = True
    
    def heal(self, amount: float) -> None:
        """
        Heal the hero.
        
        Args:
            amount: Amount of HP to restore
        """
        self.hp += amount
        if self.hp > self.max_hp:
            self.hp = self.max_hp
    
    def gain_xp(self, amount: int) -> bool:
        """
        Gain experience points.
        
        Args:
            amount: XP amount to gain
            
        Returns:
            True if hero leveled up
        """
        self.xp += amount
        
        # Check for level up
        if self.xp >= self.xp_for_next_level:
            return self._level_up()
        
        return False
    
    def _level_up(self) -> bool:
        """
        Level up the hero.
        
        Returns:
            True if level up occurred
        """
        if self.xp < self.xp_for_next_level:
            return False
        
        self.level += 1
        self.xp -= self.xp_for_next_level
        
        # Increase XP requirement (exponential growth)
        self.xp_for_next_level = int(self.xp_for_next_level * 1.5)
        
        # Heal on level up
        self.hp = self.max_hp
        
        return True
    
    def move_to(self, target_pos: Vec2) -> None:
        """
        Set a target position to move towards.
        
        Args:
            target_pos: Target position
        """
        self.target_pos = target_pos
    
    def stop(self) -> None:
        """Stop moving."""
        self.target_pos = None
        self.velocity = Vec2(0.0, 0.0)
    
    def activate_ability(self, ability_id: str, **kwargs) -> bool:
        """
        Activate a hero ability.
        
        Args:
            ability_id: ID of the ability to activate
            **kwargs: Additional parameters for the ability
            
        Returns:
            True if ability was activated successfully
        """
        if ability_id not in self._ability_map:
            return False
        
        ability = self._ability_map[ability_id]
        
        # Try to use the ability
        return ability.use()
    
    def get_ability(self, ability_id: str) -> Ability | None:
        """
        Get an ability by ID.
        
        Args:
            ability_id: ID of the ability
            
        Returns:
            Ability or None if not found
        """
        return self._ability_map.get(ability_id)
    
    def update(self, dt: float) -> None:
        """
        Update hero state.
        
        Args:
            dt: Time delta in seconds
        """
        if self.is_dead:
            return
        
        # Update abilities
        for ability in self.abilities:
            ability.update(dt)
        
        # Update movement
        if self.target_pos is not None:
            direction = self.target_pos - self._pos
            distance = (direction.x ** 2 + direction.y ** 2) ** 0.5
            
            if distance < self.speed * dt:
                # Reached target
                self._pos = self.target_pos
                self.target_pos = None
                self.velocity = Vec2(0.0, 0.0)
            else:
                # Move towards target
                if distance > 0:
                    self.velocity = Vec2(
                        direction.x / distance * self.speed,
                        direction.y / distance * self.speed
                    )
                    self._pos = self._pos + Vec2(
                        self.velocity.x * dt,
                        self.velocity.y * dt
                    )
    
    def get_xp_progress(self) -> float:
        """
        Get XP progress towards next level as a fraction.
        
        Returns:
            Value between 0.0 and 1.0
        """
        if self.xp_for_next_level == 0:
            return 1.0
        return min(1.0, self.xp / self.xp_for_next_level)


def create_hero_from_dict(data: dict) -> Hero:
    """
    Create a hero from a dictionary definition.
    
    Args:
        data: Dictionary with hero data
        
    Returns:
        Hero instance
        
    Example data:
        {
            "pos": [400, 300],
            "hp": 200,
            "max_hp": 200,
            "speed": 100,
            "abilities": [
                {"id": "strike", "name": "Mighty Strike", "cooldown": 5.0}
            ]
        }
    """
    abilities = []
    for ability_data in data.get("abilities", []):
        ability = Ability(
            id=ability_data["id"],
            name=ability_data["name"],
            cooldown=ability_data["cooldown"],
            mana_cost=ability_data.get("mana_cost", 0)
        )
        abilities.append(ability)
    
    return Hero(
        pos=Vec2(*data["pos"]),
        hp=data["hp"],
        max_hp=data["max_hp"],
        speed=data.get("speed", 100.0),
        abilities=abilities
    )
