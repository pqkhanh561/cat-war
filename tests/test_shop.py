"""Tests for shop system with build, upgrade, and sell commands."""

import pytest

from td_engine.core import Vec2
from td_engine.events import EventBus
from td_engine.map import Map, BuildPad
from td_engine.path import Path as GamePath
from td_engine.shop import BuildTowerCommand, UpgradeTowerCommand, SellTowerCommand
from td_engine.wallet import Wallet
from td_engine.world import GameModel


class FakeTower:
    """Fake tower for testing."""
    
    def __init__(self, pos: Vec2):
        self.pos = pos
        self.id = None
        self.total_spent = 100  # Default cost
        self.upgrades = []
        self._upgrade_costs = {"upgrade1": 50, "upgrade2": 75}
    
    def can_upgrade(self, upgrade_id: str) -> bool:
        """Check if upgrade is available."""
        return upgrade_id in self._upgrade_costs and upgrade_id not in self.upgrades
    
    def get_upgrade_cost(self, upgrade_id: str) -> int:
        """Get cost of an upgrade."""
        return self._upgrade_costs.get(upgrade_id, 0)
    
    def apply_upgrade(self, upgrade_id: str) -> None:
        """Apply an upgrade."""
        self.upgrades.append(upgrade_id)
        self.total_spent += self.get_upgrade_cost(upgrade_id)


def fake_tower_factory(pos: Vec2) -> FakeTower:
    """Factory function for fake towers."""
    return FakeTower(pos)


# Add cost to factory
fake_tower_factory.cost = 100


def test_build_tower_command_success():
    """Test successful tower building."""
    bus = EventBus()
    model = GameModel(bus)
    model.wallet = Wallet(bus); model.wallet.gold = 500
    model.map = Map("test", {}, [BuildPad("pad1", Vec2(100, 100), [])])
    
    cmd = BuildTowerCommand("pad1", "archer", fake_tower_factory)
    
    can_exec, reason = cmd.can_execute(model)
    assert can_exec
    assert reason == ""
    
    result = model.execute_command(cmd)
    
    assert result["success"]
    assert "tower_id" in result
    assert result["cost"] == 100
    assert len(model.towers) == 1
    assert model.wallet.gold == 400
    assert model.map.get_pad("pad1").occupied


def test_build_tower_command_pad_not_found():
    """Test building on non-existent pad."""
    bus = EventBus()
    model = GameModel(bus)
    model.wallet = Wallet(bus); model.wallet.gold = 500
    model.map = Map("test", {}, [])
    
    cmd = BuildTowerCommand("nonexistent", "archer", fake_tower_factory)
    
    can_exec, reason = cmd.can_execute(model)
    assert not can_exec
    assert "not found" in reason


def test_build_tower_command_pad_occupied():
    """Test building on occupied pad."""
    bus = EventBus()
    model = GameModel(bus)
    model.wallet = Wallet(bus); model.wallet.gold = 500
    pad = BuildPad("pad1", Vec2(100, 100), [])
    pad.occupy("existing_tower")
    model.map = Map("test", {}, [pad])
    
    cmd = BuildTowerCommand("pad1", "archer", fake_tower_factory)
    
    can_exec, reason = cmd.can_execute(model)
    assert not can_exec
    assert "occupied" in reason


def test_build_tower_command_not_enough_gold():
    """Test building without enough gold."""
    bus = EventBus()
    model = GameModel(bus)
    model.wallet = Wallet(bus); model.wallet.gold = 50
    model.map = Map("test", {}, [BuildPad("pad1", Vec2(100, 100), [])])
    
    cmd = BuildTowerCommand("pad1", "archer", fake_tower_factory)
    
    can_exec, reason = cmd.can_execute(model)
    assert not can_exec
    assert "Not enough gold" in reason


def test_build_tower_command_type_not_allowed():
    """Test building tower type not allowed on pad."""
    bus = EventBus()
    model = GameModel(bus)
    model.wallet = Wallet(bus); model.wallet.gold = 500
    model.map = Map("test", {}, [BuildPad("pad1", Vec2(100, 100), ["cannon"])])
    
    cmd = BuildTowerCommand("pad1", "archer", fake_tower_factory)
    
    can_exec, reason = cmd.can_execute(model)
    assert not can_exec
    assert "not allowed" in reason


def test_build_tower_command_emits_event():
    """Test that building tower emits event."""
    bus = EventBus()
    model = GameModel(bus)
    model.wallet = Wallet(bus); model.wallet.gold = 500
    model.map = Map("test", {}, [BuildPad("pad1", Vec2(100, 100), [])])
    
    events = []
    bus.on("tower.built.v1", lambda e: events.append(e))
    
    cmd = BuildTowerCommand("pad1", "archer", fake_tower_factory)
    result = model.execute_command(cmd)
    
    assert len(events) == 1
    event = events[0]
    assert event["topic"] == "tower.built.v1"
    assert event["data"]["tower_type"] == "archer"
    assert event["data"]["pad_id"] == "pad1"
    assert event["data"]["cost"] == 100


def test_upgrade_tower_command_success():
    """Test successful tower upgrade."""
    bus = EventBus()
    model = GameModel(bus)
    model.wallet = Wallet(bus); model.wallet.gold = 500
    
    tower = FakeTower(Vec2(100, 100))
    tower.id = "tower1"
    model.towers.append(tower)
    
    cmd = UpgradeTowerCommand("tower1", "upgrade1")
    
    can_exec, reason = cmd.can_execute(model)
    assert can_exec
    
    result = model.execute_command(cmd)
    
    assert result["success"]
    assert result["upgrade_id"] == "upgrade1"
    assert result["cost"] == 50
    assert "upgrade1" in tower.upgrades
    assert model.wallet.gold == 450


def test_upgrade_tower_command_tower_not_found():
    """Test upgrading non-existent tower."""
    bus = EventBus()
    model = GameModel(bus)
    model.wallet = Wallet(bus); model.wallet.gold = 500
    
    cmd = UpgradeTowerCommand("nonexistent", "upgrade1")
    
    can_exec, reason = cmd.can_execute(model)
    assert not can_exec
    assert "not found" in reason


def test_upgrade_tower_command_not_available():
    """Test upgrading with unavailable upgrade."""
    bus = EventBus()
    model = GameModel(bus)
    model.wallet = Wallet(bus); model.wallet.gold = 500
    
    tower = FakeTower(Vec2(100, 100))
    tower.id = "tower1"
    tower.upgrades.append("upgrade1")  # Already has this upgrade
    model.towers.append(tower)
    
    cmd = UpgradeTowerCommand("tower1", "upgrade1")
    
    can_exec, reason = cmd.can_execute(model)
    assert not can_exec
    assert "not available" in reason


def test_upgrade_tower_command_not_enough_gold():
    """Test upgrading without enough gold."""
    bus = EventBus()
    model = GameModel(bus)
    model.wallet = Wallet(bus); model.wallet.gold = 25
    
    tower = FakeTower(Vec2(100, 100))
    tower.id = "tower1"
    model.towers.append(tower)
    
    cmd = UpgradeTowerCommand("tower1", "upgrade1")
    
    can_exec, reason = cmd.can_execute(model)
    assert not can_exec
    assert "Not enough gold" in reason


def test_upgrade_tower_command_emits_event():
    """Test that upgrading tower emits event."""
    bus = EventBus()
    model = GameModel(bus)
    model.wallet = Wallet(bus); model.wallet.gold = 500
    
    tower = FakeTower(Vec2(100, 100))
    tower.id = "tower1"
    model.towers.append(tower)
    
    events = []
    bus.on("tower.upgraded.v1", lambda e: events.append(e))
    
    cmd = UpgradeTowerCommand("tower1", "upgrade1")
    result = model.execute_command(cmd)
    
    assert len(events) == 1
    event = events[0]
    assert event["topic"] == "tower.upgraded.v1"
    assert event["data"]["tower_id"] == "tower1"
    assert event["data"]["upgrade_id"] == "upgrade1"


def test_sell_tower_command_success():
    """Test successful tower selling."""
    bus = EventBus()
    model = GameModel(bus)
    model.wallet = Wallet(bus); model.wallet.gold = 100
    model.map = Map("test", {}, [BuildPad("pad1", Vec2(100, 100), [])])
    
    tower = FakeTower(Vec2(100, 100))
    tower.id = "tower1"
    tower.total_spent = 200
    model.towers.append(tower)
    
    # Occupy pad
    model.map.get_pad("pad1").occupy("tower1")
    
    cmd = SellTowerCommand("tower1")
    
    can_exec, reason = cmd.can_execute(model)
    assert can_exec
    
    result = model.execute_command(cmd)
    
    assert result["success"]
    assert result["sell_value"] == 140  # 70% of 200
    assert len(model.towers) == 0
    assert model.wallet.gold == 240  # 100 + 140
    assert not model.map.get_pad("pad1").occupied


def test_sell_tower_command_tower_not_found():
    """Test selling non-existent tower."""
    bus = EventBus()
    model = GameModel(bus)
    
    cmd = SellTowerCommand("nonexistent")
    
    can_exec, reason = cmd.can_execute(model)
    assert not can_exec
    assert "not found" in reason


def test_sell_tower_command_emits_event():
    """Test that selling tower emits event."""
    bus = EventBus()
    model = GameModel(bus)
    model.wallet = Wallet(bus); model.wallet.gold = 100
    
    tower = FakeTower(Vec2(100, 100))
    tower.id = "tower1"
    tower.total_spent = 200
    model.towers.append(tower)
    
    events = []
    bus.on("tower.sold.v1", lambda e: events.append(e))
    
    cmd = SellTowerCommand("tower1")
    result = model.execute_command(cmd)
    
    assert len(events) == 1
    event = events[0]
    assert event["topic"] == "tower.sold.v1"
    assert event["data"]["tower_id"] == "tower1"
    assert event["data"]["sell_value"] == 140


def test_build_multiple_towers():
    """Test building multiple towers on different pads."""
    bus = EventBus()
    model = GameModel(bus)
    model.wallet = Wallet(bus); model.wallet.gold = 500
    model.map = Map("test", {}, [
        BuildPad("pad1", Vec2(100, 100), []),
        BuildPad("pad2", Vec2(200, 100), [])
    ])
    
    cmd1 = BuildTowerCommand("pad1", "archer", fake_tower_factory)
    result1 = model.execute_command(cmd1)
    
    cmd2 = BuildTowerCommand("pad2", "archer", fake_tower_factory)
    result2 = model.execute_command(cmd2)
    
    assert result1["success"]
    assert result2["success"]
    assert len(model.towers) == 2
    assert model.wallet.gold == 300


def test_command_pattern_allows_undo_tracking():
    """Test that command pattern enables tracking for undo functionality."""
    bus = EventBus()
    model = GameModel(bus)
    model.wallet = Wallet(bus); model.wallet.gold = 500
    model.map = Map("test", {}, [BuildPad("pad1", Vec2(100, 100), [])])
    
    commands_executed = []
    
    cmd = BuildTowerCommand("pad1", "archer", fake_tower_factory)
    result = model.execute_command(cmd)
    
    if result["success"]:
        commands_executed.append((cmd, result))
    
    assert len(commands_executed) == 1
    assert commands_executed[0][1]["success"]

