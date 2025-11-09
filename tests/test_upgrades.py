"""Tests for tower upgrade system."""

import json
import tempfile
from pathlib import Path

import pytest

from td_engine.upgrades import (
    UpgradeDefinition,
    TowerDefinition,
    UpgradeableTower,
    TowerRegistry
)


def test_upgrade_definition_from_dict():
    """Test creating UpgradeDefinition from dictionary."""
    data = {
        "id": "upgrade1",
        "cost": 100,
        "deltas": {"damage": 10, "range": 5}
    }
    
    upgrade = UpgradeDefinition.from_dict(data)
    
    assert upgrade.id == "upgrade1"
    assert upgrade.cost == 100
    assert upgrade.deltas["damage"] == 10
    assert upgrade.deltas["range"] == 5
    assert upgrade.prereq is None


def test_upgrade_definition_with_prereq():
    """Test UpgradeDefinition with prerequisite."""
    data = {
        "id": "upgrade2",
        "cost": 150,
        "deltas": {"fire_rate": -0.5},
        "prereq": "upgrade1"
    }
    
    upgrade = UpgradeDefinition.from_dict(data)
    
    assert upgrade.prereq == "upgrade1"


def test_tower_definition_from_dict():
    """Test creating TowerDefinition from dictionary."""
    data = {
        "id": "archer",
        "cost": 100,
        "stats": {"range": 120, "damage": 12},
        "upgrades": [
            {"id": "upgrade1", "cost": 50, "deltas": {"damage": 5}}
        ]
    }
    
    tower_def = TowerDefinition.from_dict(data)
    
    assert tower_def.id == "archer"
    assert tower_def.cost == 100
    assert tower_def.stats["range"] == 120
    assert len(tower_def.upgrades) == 1
    assert tower_def.upgrades[0].id == "upgrade1"


def test_tower_definition_load():
    """Test loading TowerDefinition from JSON file."""
    data = {
        "id": "archer",
        "cost": 100,
        "stats": {"range": 120, "damage": 12},
        "upgrades": [
            {"id": "upgrade1", "cost": 50, "deltas": {"damage": 5}}
        ]
    }
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(data, f)
        temp_path = f.name
    
    try:
        tower_def = TowerDefinition.load(temp_path)
        
        assert tower_def.id == "archer"
        assert tower_def.cost == 100
    finally:
        Path(temp_path).unlink()


def test_upgradeable_tower_init():
    """Test UpgradeableTower initialization."""
    tower_def = TowerDefinition(
        id="archer",
        cost=100,
        stats={"range": 120, "damage": 12},
        upgrades=[
            UpgradeDefinition("upgrade1", 50, {"damage": 5})
        ]
    )
    
    tower = UpgradeableTower(tower_def)
    
    assert tower.stats["range"] == 120
    assert tower.stats["damage"] == 12
    assert tower.total_spent == 100
    assert len(tower.applied_upgrades) == 0


def test_upgradeable_tower_can_upgrade():
    """Test checking if upgrade is available."""
    tower_def = TowerDefinition(
        id="archer",
        cost=100,
        stats={"damage": 12},
        upgrades=[
            UpgradeDefinition("upgrade1", 50, {"damage": 5}),
            UpgradeDefinition("upgrade2", 75, {"damage": 10}, prereq="upgrade1")
        ]
    )
    
    tower = UpgradeableTower(tower_def)
    
    # upgrade1 should be available
    assert tower.can_upgrade("upgrade1")
    
    # upgrade2 requires upgrade1
    assert not tower.can_upgrade("upgrade2")
    
    # Apply upgrade1
    tower.apply_upgrade("upgrade1")
    
    # Now upgrade1 is not available (already applied)
    assert not tower.can_upgrade("upgrade1")
    
    # But upgrade2 is now available
    assert tower.can_upgrade("upgrade2")


def test_upgradeable_tower_apply_upgrade():
    """Test applying an upgrade."""
    tower_def = TowerDefinition(
        id="archer",
        cost=100,
        stats={"damage": 12, "range": 120},
        upgrades=[
            UpgradeDefinition("damage_boost", 50, {"damage": 5})
        ]
    )
    
    tower = UpgradeableTower(tower_def)
    
    initial_damage = tower.stats["damage"]
    tower.apply_upgrade("damage_boost")
    
    assert tower.stats["damage"] == initial_damage + 5
    assert "damage_boost" in tower.applied_upgrades
    assert tower.total_spent == 150  # 100 + 50


def test_upgradeable_tower_apply_multiple_upgrades():
    """Test applying multiple upgrades."""
    tower_def = TowerDefinition(
        id="archer",
        cost=100,
        stats={"damage": 12, "range": 120},
        upgrades=[
            UpgradeDefinition("upgrade1", 50, {"damage": 5}),
            UpgradeDefinition("upgrade2", 75, {"range": 20})
        ]
    )
    
    tower = UpgradeableTower(tower_def)
    
    tower.apply_upgrade("upgrade1")
    tower.apply_upgrade("upgrade2")
    
    assert tower.stats["damage"] == 17
    assert tower.stats["range"] == 140
    assert tower.total_spent == 225  # 100 + 50 + 75


def test_upgradeable_tower_prerequisite_enforcement():
    """Test that prerequisites are enforced."""
    tower_def = TowerDefinition(
        id="archer",
        cost=100,
        stats={"damage": 12},
        upgrades=[
            UpgradeDefinition("upgrade1", 50, {"damage": 5}),
            UpgradeDefinition("upgrade2", 75, {"damage": 10}, prereq="upgrade1")
        ]
    )
    
    tower = UpgradeableTower(tower_def)
    
    # Try to apply upgrade2 without upgrade1
    with pytest.raises(ValueError, match="Cannot apply upgrade"):
        tower.apply_upgrade("upgrade2")
    
    # Apply upgrade1 first
    tower.apply_upgrade("upgrade1")
    
    # Now upgrade2 should work
    tower.apply_upgrade("upgrade2")
    assert tower.stats["damage"] == 27  # 12 + 5 + 10


def test_upgradeable_tower_cannot_apply_twice():
    """Test that same upgrade cannot be applied twice."""
    tower_def = TowerDefinition(
        id="archer",
        cost=100,
        stats={"damage": 12},
        upgrades=[
            UpgradeDefinition("upgrade1", 50, {"damage": 5})
        ]
    )
    
    tower = UpgradeableTower(tower_def)
    
    tower.apply_upgrade("upgrade1")
    
    # Try to apply again
    with pytest.raises(ValueError):
        tower.apply_upgrade("upgrade1")


def test_upgradeable_tower_get_upgrade_cost():
    """Test getting upgrade cost."""
    tower_def = TowerDefinition(
        id="archer",
        cost=100,
        stats={"damage": 12},
        upgrades=[
            UpgradeDefinition("upgrade1", 50, {"damage": 5}),
            UpgradeDefinition("upgrade2", 75, {"damage": 10})
        ]
    )
    
    tower = UpgradeableTower(tower_def)
    
    assert tower.get_upgrade_cost("upgrade1") == 50
    assert tower.get_upgrade_cost("upgrade2") == 75
    assert tower.get_upgrade_cost("nonexistent") == 0


def test_upgradeable_tower_get_available_upgrades():
    """Test getting list of available upgrades."""
    tower_def = TowerDefinition(
        id="archer",
        cost=100,
        stats={"damage": 12},
        upgrades=[
            UpgradeDefinition("upgrade1", 50, {"damage": 5}),
            UpgradeDefinition("upgrade2", 75, {"damage": 10}, prereq="upgrade1"),
            UpgradeDefinition("upgrade3", 100, {"range": 20})
        ]
    )
    
    tower = UpgradeableTower(tower_def)
    
    available = tower.get_available_upgrades()
    
    # Should have upgrade1 and upgrade3 (not upgrade2 due to prereq)
    assert len(available) == 2
    ids = [u.id for u in available]
    assert "upgrade1" in ids
    assert "upgrade3" in ids


def test_upgradeable_tower_get_stat():
    """Test getting stat values."""
    tower_def = TowerDefinition(
        id="archer",
        cost=100,
        stats={"damage": 12, "range": 120},
        upgrades=[]
    )
    
    tower = UpgradeableTower(tower_def)
    
    assert tower.get_stat("damage") == 12
    assert tower.get_stat("range") == 120
    assert tower.get_stat("nonexistent") is None
    assert tower.get_stat("nonexistent", 99) == 99


def test_upgradeable_tower_new_stat_from_upgrade():
    """Test that upgrades can add new stats."""
    tower_def = TowerDefinition(
        id="archer",
        cost=100,
        stats={"damage": 12},
        upgrades=[
            UpgradeDefinition("poison", 75, {"poison_damage": 5})
        ]
    )
    
    tower = UpgradeableTower(tower_def)
    
    assert "poison_damage" not in tower.stats
    
    tower.apply_upgrade("poison")
    
    assert tower.stats["poison_damage"] == 5


def test_tower_registry_register():
    """Test registering tower definition."""
    registry = TowerRegistry()
    tower_def = TowerDefinition("archer", 100, {"damage": 12}, [])
    
    registry.register(tower_def)
    
    assert registry.get("archer") is tower_def


def test_tower_registry_load_from_file():
    """Test loading and registering from file."""
    data = {
        "id": "archer",
        "cost": 100,
        "stats": {"damage": 12},
        "upgrades": []
    }
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(data, f)
        temp_path = f.name
    
    try:
        registry = TowerRegistry()
        tower_def = registry.load_from_file(temp_path)
        
        assert tower_def.id == "archer"
        assert registry.get("archer") is tower_def
    finally:
        Path(temp_path).unlink()


def test_tower_registry_get_all():
    """Test getting all registered towers."""
    registry = TowerRegistry()
    tower1 = TowerDefinition("archer", 100, {}, [])
    tower2 = TowerDefinition("cannon", 200, {}, [])
    
    registry.register(tower1)
    registry.register(tower2)
    
    all_towers = registry.get_all()
    
    assert len(all_towers) == 2
    assert tower1 in all_towers
    assert tower2 in all_towers


def test_complex_upgrade_tree():
    """Test complex upgrade tree with multiple branches."""
    tower_def = TowerDefinition(
        id="archer",
        cost=100,
        stats={"damage": 12, "range": 120, "fire_rate": 1.0},
        upgrades=[
            UpgradeDefinition("barrage", 120, {"fire_rate": -0.5}),
            UpgradeDefinition("sharp", 150, {"damage": 8}, prereq="barrage"),
            UpgradeDefinition("longbow", 100, {"range": 50}),
            UpgradeDefinition("master", 200, {"damage": 10, "range": 30}, prereq="sharp")
        ]
    )
    
    tower = UpgradeableTower(tower_def)
    
    # Apply upgrade path: barrage -> sharp -> master
    tower.apply_upgrade("barrage")
    assert tower.stats["fire_rate"] == 0.5
    
    tower.apply_upgrade("sharp")
    assert tower.stats["damage"] == 20  # 12 + 8
    
    # Also apply longbow (independent branch)
    tower.apply_upgrade("longbow")
    assert tower.stats["range"] == 170  # 120 + 50
    
    # Apply master (requires sharp)
    tower.apply_upgrade("master")
    assert tower.stats["damage"] == 30  # 20 + 10
    assert tower.stats["range"] == 200  # 170 + 30
    
    # Total spent: 100 + 120 + 150 + 100 + 200 = 670
    assert tower.total_spent == 670
