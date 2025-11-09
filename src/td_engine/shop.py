"""Shop system with command pattern for tower building, upgrading, and selling."""

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

from td_engine.core import Vec2


class Command(ABC):
    """Base class for all commands."""
    
    @abstractmethod
    def execute(self, game_model: Any) -> dict[str, Any]:
        """
        Execute the command.
        
        Args:
            game_model: The game model to execute the command on
            
        Returns:
            Result dictionary with status and data
        """
        ...
    
    @abstractmethod
    def can_execute(self, game_model: Any) -> tuple[bool, str]:
        """
        Check if the command can be executed.
        
        Args:
            game_model: The game model to check against
            
        Returns:
            Tuple of (can_execute, reason_if_not)
        """
        ...


class BuildTowerCommand(Command):
    """Command to build a tower on a build pad."""
    
    def __init__(self, pad_id: str, tower_type: str, tower_factory: Any):
        """
        Initialize build tower command.
        
        Args:
            pad_id: ID of the build pad
            tower_type: Type of tower to build
            tower_factory: Factory function to create the tower
        """
        self.pad_id = pad_id
        self.tower_type = tower_type
        self.tower_factory = tower_factory
    
    def can_execute(self, game_model: Any) -> tuple[bool, str]:
        """Check if tower can be built."""
        # Check if map exists
        if not hasattr(game_model, 'map') or game_model.map is None:
            return False, "No map loaded"
        
        # Check if pad exists
        pad = game_model.map.get_pad(self.pad_id)
        if pad is None:
            return False, f"Build pad '{self.pad_id}' not found"
        
        # Check if pad is occupied
        if pad.occupied:
            return False, f"Build pad '{self.pad_id}' is already occupied"
        
        # Check if tower type is allowed on this pad
        if not pad.can_build(self.tower_type):
            return False, f"Tower type '{self.tower_type}' not allowed on this pad"
        
        # Check if player has enough gold
        tower_cost = getattr(self.tower_factory, 'cost', 0)
        if hasattr(game_model, 'wallet'):
            if game_model.wallet.gold < tower_cost:
                return False, f"Not enough gold (need {tower_cost}, have {game_model.wallet.gold})"
        
        return True, ""
    
    def execute(self, game_model: Any) -> dict[str, Any]:
        """Execute the build tower command."""
        can_exec, reason = self.can_execute(game_model)
        if not can_exec:
            return {
                "success": False,
                "reason": reason
            }
        
        # Get pad
        pad = game_model.map.get_pad(self.pad_id)
        
        # Create tower
        tower = self.tower_factory(pos=pad.pos)
        tower_id = f"tower_{len(game_model.towers)}"
        tower.id = tower_id
        
        # Add tower to game
        game_model.towers.append(tower)
        
        # Occupy pad
        pad.occupy(tower_id)
        
        # Deduct gold
        tower_cost = getattr(self.tower_factory, 'cost', 0)
        if hasattr(game_model, 'wallet'):
            game_model.wallet.spend(tower_cost)
        
        # Emit event
        if hasattr(game_model, 'bus'):
            payload = {
                "topic": "tower.built.v1",
                "version": "1.0.0",
                "timestamp": int(time.time() * 1000),
                "seed": getattr(game_model, 'seed', None),
                "data": {
                    "tower_id": tower_id,
                    "tower_type": self.tower_type,
                    "pad_id": self.pad_id,
                    "pos": {"x": pad.pos.x, "y": pad.pos.y},
                    "cost": tower_cost
                }
            }
            game_model.bus.emit("tower.built.v1", payload)
        
        return {
            "success": True,
            "tower_id": tower_id,
            "cost": tower_cost
        }


class UpgradeTowerCommand(Command):
    """Command to upgrade a tower."""
    
    def __init__(self, tower_id: str, upgrade_id: str):
        """
        Initialize upgrade tower command.
        
        Args:
            tower_id: ID of the tower to upgrade
            upgrade_id: ID of the upgrade to apply
        """
        self.tower_id = tower_id
        self.upgrade_id = upgrade_id
    
    def can_execute(self, game_model: Any) -> tuple[bool, str]:
        """Check if tower can be upgraded."""
        # Find tower
        tower = None
        for t in game_model.towers:
            if getattr(t, 'id', None) == self.tower_id:
                tower = t
                break
        
        if tower is None:
            return False, f"Tower '{self.tower_id}' not found"
        
        # Check if tower has upgrades
        if not hasattr(tower, 'upgrades') or not hasattr(tower, 'can_upgrade'):
            return False, "Tower does not support upgrades"
        
        # Check if upgrade is available
        if not tower.can_upgrade(self.upgrade_id):
            return False, f"Upgrade '{self.upgrade_id}' not available"
        
        # Check gold
        upgrade_cost = tower.get_upgrade_cost(self.upgrade_id)
        if hasattr(game_model, 'wallet'):
            if game_model.wallet.gold < upgrade_cost:
                return False, f"Not enough gold (need {upgrade_cost}, have {game_model.wallet.gold})"
        
        return True, ""
    
    def execute(self, game_model: Any) -> dict[str, Any]:
        """Execute the upgrade tower command."""
        can_exec, reason = self.can_execute(game_model)
        if not can_exec:
            return {
                "success": False,
                "reason": reason
            }
        
        # Find tower
        tower = None
        for t in game_model.towers:
            if getattr(t, 'id', None) == self.tower_id:
                tower = t
                break
        
        # Get upgrade cost before applying
        upgrade_cost = tower.get_upgrade_cost(self.upgrade_id)
        
        # Apply upgrade
        tower.apply_upgrade(self.upgrade_id)
        
        # Deduct gold
        if hasattr(game_model, 'wallet'):
            game_model.wallet.spend(upgrade_cost)
        
        # Emit event
        if hasattr(game_model, 'bus'):
            payload = {
                "topic": "tower.upgraded.v1",
                "version": "1.0.0",
                "timestamp": int(time.time() * 1000),
                "seed": getattr(game_model, 'seed', None),
                "data": {
                    "tower_id": self.tower_id,
                    "upgrade_id": self.upgrade_id,
                    "cost": upgrade_cost
                }
            }
            game_model.bus.emit("tower.upgraded.v1", payload)
        
        return {
            "success": True,
            "upgrade_id": self.upgrade_id,
            "cost": upgrade_cost
        }


class SellTowerCommand(Command):
    """Command to sell a tower."""
    
    def __init__(self, tower_id: str):
        """
        Initialize sell tower command.
        
        Args:
            tower_id: ID of the tower to sell
        """
        self.tower_id = tower_id
    
    def can_execute(self, game_model: Any) -> tuple[bool, str]:
        """Check if tower can be sold."""
        # Find tower
        tower = None
        for t in game_model.towers:
            if getattr(t, 'id', None) == self.tower_id:
                tower = t
                break
        
        if tower is None:
            return False, f"Tower '{self.tower_id}' not found"
        
        return True, ""
    
    def execute(self, game_model: Any) -> dict[str, Any]:
        """Execute the sell tower command."""
        can_exec, reason = self.can_execute(game_model)
        if not can_exec:
            return {
                "success": False,
                "reason": reason
            }
        
        # Find tower
        tower = None
        tower_index = -1
        for i, t in enumerate(game_model.towers):
            if getattr(t, 'id', None) == self.tower_id:
                tower = t
                tower_index = i
                break
        
        # Calculate sell value (70% of total spent)
        total_spent = getattr(tower, 'total_spent', 0)
        sell_value = int(total_spent * 0.7)
        
        # Find and vacate the pad
        if hasattr(game_model, 'map') and game_model.map is not None:
            for pad in game_model.map.pads:
                if pad.tower_id == self.tower_id:
                    pad.vacate()
                    break
        
        # Remove tower
        game_model.towers.pop(tower_index)
        
        # Add gold
        if hasattr(game_model, 'wallet'):
            game_model.wallet.earn(sell_value)
        
        # Emit event
        if hasattr(game_model, 'bus'):
            payload = {
                "topic": "tower.sold.v1",
                "version": "1.0.0",
                "timestamp": int(time.time() * 1000),
                "seed": getattr(game_model, 'seed', None),
                "data": {
                    "tower_id": self.tower_id,
                    "sell_value": sell_value
                }
            }
            game_model.bus.emit("tower.sold.v1", payload)
        
        return {
            "success": True,
            "sell_value": sell_value
        }
