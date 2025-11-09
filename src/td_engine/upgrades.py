"""Tower upgrade system with JSON-based upgrade trees."""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class UpgradeDefinition:
    """Definition of a single upgrade."""
    
    id: str  # Unique identifier
    cost: int  # Gold cost
    deltas: dict[str, Any]  # Stat modifications
    prereq: str | None = None  # Required prerequisite upgrade ID
    
    @classmethod
    def from_dict(cls, data: dict) -> "UpgradeDefinition":
        """Create UpgradeDefinition from dictionary."""
        return cls(
            id=data["id"],
            cost=data["cost"],
            deltas=data.get("deltas", {}),
            prereq=data.get("prereq", None)
        )


@dataclass
class TowerDefinition:
    """Definition of a tower type with stats and upgrades."""
    
    id: str  # Tower type identifier
    cost: int  # Build cost
    stats: dict[str, Any]  # Base stats
    upgrades: list[UpgradeDefinition]  # Available upgrades
    
    @classmethod
    def from_dict(cls, data: dict) -> "TowerDefinition":
        """Create TowerDefinition from dictionary."""
        upgrades = [UpgradeDefinition.from_dict(u) for u in data.get("upgrades", [])]
        return cls(
            id=data["id"],
            cost=data["cost"],
            stats=data.get("stats", {}),
            upgrades=upgrades
        )
    
    @classmethod
    def load(cls, path: str | Path) -> "TowerDefinition":
        """Load tower definition from JSON file."""
        with open(path, 'r') as f:
            data = json.load(f)
        return cls.from_dict(data)


class UpgradeableTower:
    """
    Mixin class for towers that support upgrades.
    
    Towers should inherit from this and call super().__init__() with
    a TowerDefinition to enable upgrade functionality.
    """
    
    def __init__(self, tower_def: TowerDefinition, **kwargs):
        """
        Initialize upgradeable tower.
        
        Args:
            tower_def: Tower definition with stats and upgrades
            **kwargs: Additional tower-specific arguments
        """
        self.tower_def = tower_def
        self.stats = tower_def.stats.copy()
        self.applied_upgrades: list[str] = []
        self.total_spent = tower_def.cost
        
        # Build upgrade lookup
        self._upgrade_map = {u.id: u for u in tower_def.upgrades}
    
    def can_upgrade(self, upgrade_id: str) -> bool:
        """
        Check if an upgrade is available.
        
        Args:
            upgrade_id: ID of the upgrade to check
            
        Returns:
            True if upgrade can be applied
        """
        # Check if upgrade exists
        if upgrade_id not in self._upgrade_map:
            return False
        
        # Check if already applied
        if upgrade_id in self.applied_upgrades:
            return False
        
        # Check prerequisite
        upgrade = self._upgrade_map[upgrade_id]
        if upgrade.prereq and upgrade.prereq not in self.applied_upgrades:
            return False
        
        return True
    
    def get_upgrade_cost(self, upgrade_id: str) -> int:
        """
        Get the cost of an upgrade.
        
        Args:
            upgrade_id: ID of the upgrade
            
        Returns:
            Cost in gold
        """
        if upgrade_id not in self._upgrade_map:
            return 0
        return self._upgrade_map[upgrade_id].cost
    
    def apply_upgrade(self, upgrade_id: str) -> None:
        """
        Apply an upgrade to this tower.
        
        Args:
            upgrade_id: ID of the upgrade to apply
            
        Raises:
            ValueError: If upgrade cannot be applied
        """
        if not self.can_upgrade(upgrade_id):
            raise ValueError(f"Cannot apply upgrade '{upgrade_id}'")
        
        upgrade = self._upgrade_map[upgrade_id]
        
        # Apply stat deltas
        for stat, delta in upgrade.deltas.items():
            if stat in self.stats:
                self.stats[stat] += delta
            else:
                self.stats[stat] = delta
        
        # Track upgrade
        self.applied_upgrades.append(upgrade_id)
        self.total_spent += upgrade.cost
    
    def get_available_upgrades(self) -> list[UpgradeDefinition]:
        """
        Get list of upgrades that can currently be applied.
        
        Returns:
            List of UpgradeDefinition objects
        """
        return [
            self._upgrade_map[uid]
            for uid in self._upgrade_map.keys()
            if self.can_upgrade(uid)
        ]
    
    def get_stat(self, stat_name: str, default: Any = None) -> Any:
        """
        Get current value of a stat.
        
        Args:
            stat_name: Name of the stat
            default: Default value if stat doesn't exist
            
        Returns:
            Current stat value
        """
        return self.stats.get(stat_name, default)


class TowerRegistry:
    """Registry for loading and managing tower definitions."""
    
    def __init__(self):
        """Initialize empty registry."""
        self._definitions: dict[str, TowerDefinition] = {}
    
    def register(self, tower_def: TowerDefinition) -> None:
        """
        Register a tower definition.
        
        Args:
            tower_def: Tower definition to register
        """
        self._definitions[tower_def.id] = tower_def
    
    def load_from_file(self, path: str | Path) -> TowerDefinition:
        """
        Load and register a tower definition from file.
        
        Args:
            path: Path to tower JSON file
            
        Returns:
            Loaded TowerDefinition
        """
        tower_def = TowerDefinition.load(path)
        self.register(tower_def)
        return tower_def
    
    def get(self, tower_id: str) -> TowerDefinition | None:
        """
        Get a tower definition by ID.
        
        Args:
            tower_id: Tower type identifier
            
        Returns:
            TowerDefinition or None if not found
        """
        return self._definitions.get(tower_id)
    
    def get_all(self) -> list[TowerDefinition]:
        """Get all registered tower definitions."""
        return list(self._definitions.values())


# Global registry instance
registry = TowerRegistry()
