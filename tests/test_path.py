"""Tests for path.py module."""

import pytest
from td_engine.path import Path
from td_engine.core import Vec2


def test_path_total_length():
    """Test that Path calculates total length correctly."""
    path = Path([Vec2(0, 0), Vec2(10, 0), Vec2(10, 10)])
    # 10 + 10 = 20
    assert path.total_length == 20.0


def test_path_sample_at_start():
    """Test sampling at the start of the path."""
    path = Path([Vec2(0, 0), Vec2(10, 0)])
    pos = path.sample(0.0)
    assert pos.x == 0.0
    assert pos.y == 0.0


def test_path_sample_at_end():
    """Test sampling at the end of the path."""
    path = Path([Vec2(0, 0), Vec2(10, 0)])
    pos = path.sample(1.0)
    assert pos.x == 10.0
    assert pos.y == 0.0


def test_path_sample_midpoint():
    """Test sampling at the midpoint of the path."""
    path = Path([Vec2(0, 0), Vec2(10, 0)])
    pos = path.sample(0.5)
    assert abs(pos.x - 5.0) < 0.001
    assert abs(pos.y - 0.0) < 0.001


def test_path_next_waypoint():
    """Test getting the next waypoint."""
    path = Path([Vec2(0, 0), Vec2(10, 0), Vec2(10, 10)])
    
    wp, idx = path.next_waypoint(0)
    assert wp.x == 10.0
    assert wp.y == 0.0
    assert idx == 1
    
    wp, idx = path.next_waypoint(1)
    assert wp.x == 10.0
    assert wp.y == 10.0
    assert idx == 2
    
    wp, idx = path.next_waypoint(2)
    assert wp is None
    assert idx == 3


def test_path_distance_along_at_start():
    """Test distance_along() at the start of the path."""
    path = Path([Vec2(0, 0), Vec2(10, 0), Vec2(20, 0)])
    
    # At waypoint 0, position at start
    distance = path.distance_along(0, Vec2(0, 0))
    assert abs(distance - 0.0) < 0.001


def test_path_distance_along_partway_first_segment():
    """Test distance_along() partway through first segment."""
    path = Path([Vec2(0, 0), Vec2(10, 0), Vec2(20, 0)])
    
    # Heading to waypoint 1, currently at x=5
    distance = path.distance_along(1, Vec2(5, 0))
    assert abs(distance - 5.0) < 0.001


def test_path_distance_along_at_waypoint():
    """Test distance_along() exactly at a waypoint."""
    path = Path([Vec2(0, 0), Vec2(10, 0), Vec2(20, 0)])
    
    # At waypoint 1, heading to waypoint 2
    distance = path.distance_along(2, Vec2(10, 0))
    assert abs(distance - 10.0) < 0.001


def test_path_distance_along_partway_second_segment():
    """Test distance_along() partway through second segment."""
    path = Path([Vec2(0, 0), Vec2(10, 0), Vec2(20, 0)])
    
    # Heading to waypoint 2, currently at x=15
    distance = path.distance_along(2, Vec2(15, 0))
    assert abs(distance - 15.0) < 0.001


def test_path_distance_along_at_end():
    """Test distance_along() at the end of the path."""
    path = Path([Vec2(0, 0), Vec2(10, 0), Vec2(20, 0)])
    
    # Past all waypoints, at end position
    distance = path.distance_along(3, Vec2(20, 0))
    assert abs(distance - 20.0) < 0.001


def test_path_distance_along_non_straight_path():
    """Test distance_along() on a path with turns."""
    path = Path([Vec2(0, 0), Vec2(10, 0), Vec2(10, 10)])
    
    # Total length: 10 + 10 = 20
    # Heading to waypoint 2, at position (10, 5)
    distance = path.distance_along(2, Vec2(10, 5))
    # Distance: 10 (first segment) + 5 (halfway through second) = 15
    assert abs(distance - 15.0) < 0.001


def test_path_distance_along_enables_comparison():
    """Test that distance_along() enables accurate progress comparison."""
    path = Path([Vec2(0, 0), Vec2(100, 0)])
    
    # Enemy A at x=50
    distance_a = path.distance_along(1, Vec2(50, 0))
    
    # Enemy B at x=51
    distance_b = path.distance_along(1, Vec2(51, 0))
    
    # B should be further along
    assert distance_b > distance_a
    assert abs(distance_b - distance_a - 1.0) < 0.001


def test_path_len():
    """Test that len() returns number of waypoints."""
    path = Path([Vec2(0, 0), Vec2(10, 0), Vec2(20, 0)])
    assert len(path) == 3
