"""Tests for map system with lanes and build pads."""

import json
import tempfile
from pathlib import Path

import pytest

from td_engine.core import Vec2
from td_engine.map import Map, BuildPad
from td_engine.path import Path as GamePath


def test_build_pad_can_build_when_empty():
    """Test that BuildPad allows building when empty."""
    pad = BuildPad(id="pad1", pos=Vec2(100, 100), allowed_types=["archer", "cannon"])
    
    assert pad.can_build("archer")
    assert pad.can_build("cannon")
    assert not pad.can_build("mage")


def test_build_pad_can_build_any_when_allowed_empty():
    """Test that empty allowed_types list means any type allowed."""
    pad = BuildPad(id="pad1", pos=Vec2(100, 100), allowed_types=[])
    
    assert pad.can_build("archer")
    assert pad.can_build("cannon")
    assert pad.can_build("mage")
    assert pad.can_build("anything")


def test_build_pad_cannot_build_when_occupied():
    """Test that BuildPad prevents building when occupied."""
    pad = BuildPad(id="pad1", pos=Vec2(100, 100), allowed_types=["archer"])
    pad.occupy("tower123")
    
    assert not pad.can_build("archer")


def test_build_pad_occupy_and_vacate():
    """Test occupying and vacating a build pad."""
    pad = BuildPad(id="pad1", pos=Vec2(100, 100), allowed_types=[])
    
    assert not pad.occupied
    assert pad.tower_id is None
    
    pad.occupy("tower123")
    assert pad.occupied
    assert pad.tower_id == "tower123"
    
    pad.vacate()
    assert not pad.occupied
    assert pad.tower_id is None


def test_map_init():
    """Test Map initialization."""
    paths = {
        "center": GamePath([Vec2(0, 100), Vec2(800, 100)]),
        "left": GamePath([Vec2(0, 50), Vec2(800, 50)])
    }
    pads = [
        BuildPad("pad1", Vec2(100, 200), ["archer"]),
        BuildPad("pad2", Vec2(200, 200), ["cannon"])
    ]
    
    map_obj = Map("test_map", paths, pads)
    
    assert map_obj.name == "test_map"
    assert len(map_obj.paths) == 2
    assert len(map_obj.pads) == 2


def test_map_get_path():
    """Test getting a path by lane name."""
    path_center = GamePath([Vec2(0, 100), Vec2(800, 100)])
    paths = {"center": path_center}
    
    map_obj = Map("test", paths, [])
    
    assert map_obj.get_path("center") is path_center
    assert map_obj.get_path("nonexistent") is None


def test_map_get_pad():
    """Test getting a build pad by ID."""
    pad1 = BuildPad("pad1", Vec2(100, 200), [])
    pad2 = BuildPad("pad2", Vec2(200, 200), [])
    
    map_obj = Map("test", {}, [pad1, pad2])
    
    assert map_obj.get_pad("pad1") is pad1
    assert map_obj.get_pad("pad2") is pad2
    assert map_obj.get_pad("nonexistent") is None


def test_map_load_from_json():
    """Test loading a map from JSON file."""
    map_data = {
        "name": "map1",
        "lanes": {
            "center": {"waypoints": [[0, 600], [400, 300], [800, 0]]},
            "left": {"waypoints": [[0, 500], [300, 200], [800, 0]]}
        },
        "pads": [
            {"id": "padA", "pos": [100, 250], "allowed": ["archer", "cannon"]},
            {"id": "padB", "pos": [200, 250], "allowed": []}
        ]
    }
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(map_data, f)
        temp_path = f.name
    
    try:
        map_obj = Map.load(temp_path)
        
        assert map_obj.name == "map1"
        assert len(map_obj.paths) == 2
        assert "center" in map_obj.paths
        assert "left" in map_obj.paths
        
        # Check center path
        center_path = map_obj.get_path("center")
        assert center_path is not None
        assert len(center_path.waypoints) == 3
        
        # Check pads
        assert len(map_obj.pads) == 2
        pad_a = map_obj.get_pad("padA")
        assert pad_a is not None
        assert pad_a.pos.x == 100
        assert pad_a.pos.y == 250
        assert "archer" in pad_a.allowed_types
        assert "cannon" in pad_a.allowed_types
    finally:
        Path(temp_path).unlink()


def test_map_get_available_pads_all():
    """Test getting all available pads."""
    pad1 = BuildPad("pad1", Vec2(100, 200), ["archer"])
    pad2 = BuildPad("pad2", Vec2(200, 200), ["cannon"])
    pad3 = BuildPad("pad3", Vec2(300, 200), [])
    pad3.occupy("tower1")
    
    map_obj = Map("test", {}, [pad1, pad2, pad3])
    
    available = map_obj.get_available_pads()
    
    assert len(available) == 2
    assert pad1 in available
    assert pad2 in available
    assert pad3 not in available


def test_map_get_available_pads_by_type():
    """Test getting available pads filtered by tower type."""
    pad1 = BuildPad("pad1", Vec2(100, 200), ["archer"])
    pad2 = BuildPad("pad2", Vec2(200, 200), ["cannon"])
    pad3 = BuildPad("pad3", Vec2(300, 200), ["archer", "cannon"])
    
    map_obj = Map("test", {}, [pad1, pad2, pad3])
    
    archer_pads = map_obj.get_available_pads("archer")
    assert len(archer_pads) == 2
    assert pad1 in archer_pads
    assert pad3 in archer_pads
    
    cannon_pads = map_obj.get_available_pads("cannon")
    assert len(cannon_pads) == 2
    assert pad2 in cannon_pads
    assert pad3 in cannon_pads
    
    mage_pads = map_obj.get_available_pads("mage")
    assert len(mage_pads) == 0


def test_map_get_occupied_pads():
    """Test getting occupied pads."""
    pad1 = BuildPad("pad1", Vec2(100, 200), [])
    pad2 = BuildPad("pad2", Vec2(200, 200), [])
    pad2.occupy("tower1")
    pad3 = BuildPad("pad3", Vec2(300, 200), [])
    pad3.occupy("tower2")
    
    map_obj = Map("test", {}, [pad1, pad2, pad3])
    
    occupied = map_obj.get_occupied_pads()
    
    assert len(occupied) == 2
    assert pad2 in occupied
    assert pad3 in occupied


def test_map_get_pad_at_position():
    """Test finding a pad near a position."""
    pad1 = BuildPad("pad1", Vec2(100, 200), [])
    pad2 = BuildPad("pad2", Vec2(300, 200), [])
    
    map_obj = Map("test", {}, [pad1, pad2])
    
    # Should find pad1
    found = map_obj.get_pad_at_position(Vec2(105, 205), tolerance=20.0)
    assert found is pad1
    
    # Should find pad2
    found = map_obj.get_pad_at_position(Vec2(295, 195), tolerance=20.0)
    assert found is pad2
    
    # Should find nothing (too far)
    found = map_obj.get_pad_at_position(Vec2(500, 500), tolerance=20.0)
    assert found is None


def test_map_lane_names():
    """Test lane_names property."""
    paths = {
        "center": GamePath([Vec2(0, 100), Vec2(800, 100)]),
        "left": GamePath([Vec2(0, 50), Vec2(800, 50)]),
        "right": GamePath([Vec2(0, 150), Vec2(800, 150)])
    }
    
    map_obj = Map("test", paths, [])
    
    lane_names = map_obj.lane_names
    assert len(lane_names) == 3
    assert "center" in lane_names
    assert "left" in lane_names
    assert "right" in lane_names


def test_map_pad_count():
    """Test pad_count property."""
    pads = [
        BuildPad("pad1", Vec2(100, 200), []),
        BuildPad("pad2", Vec2(200, 200), []),
        BuildPad("pad3", Vec2(300, 200), [])
    ]
    
    map_obj = Map("test", {}, pads)
    
    assert map_obj.pad_count == 3


def test_map_empty():
    """Test map with no lanes or pads."""
    map_obj = Map("empty", {}, [])
    
    assert map_obj.name == "empty"
    assert len(map_obj.paths) == 0
    assert len(map_obj.pads) == 0
    assert map_obj.lane_names == []
    assert map_obj.pad_count == 0


def test_map_load_default_name():
    """Test that map gets default name if not specified in JSON."""
    map_data = {
        "lanes": {},
        "pads": []
    }
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(map_data, f)
        temp_path = f.name
    
    try:
        map_obj = Map.load(temp_path)
        assert map_obj.name == "unnamed"
    finally:
        Path(temp_path).unlink()
