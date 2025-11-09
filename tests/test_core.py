"""Tests for core.py module."""

import pytest
from td_engine.core import Vec2


def test_vec2_add():
    """Test Vec2.add returns expected vector."""
    v = Vec2(1.0, 2.0)
    result = v.add(3.0, 4.0)
    assert result.x == 4.0
    assert result.y == 6.0
    # Original should be unchanged
    assert v.x == 1.0
    assert v.y == 2.0


def test_vec2_distance_to():
    """Test distance calculation between two vectors."""
    v1 = Vec2(0.0, 0.0)
    v2 = Vec2(3.0, 4.0)
    assert v1.distance_to(v2) == 5.0


def test_vec2_direction_to():
    """Test direction vector calculation."""
    v1 = Vec2(0.0, 0.0)
    v2 = Vec2(3.0, 4.0)
    direction = v1.direction_to(v2)
    # Should be normalized (length = 1)
    assert abs(direction.x - 0.6) < 0.001
    assert abs(direction.y - 0.8) < 0.001


def test_vec2_operators():
    """Test Vec2 operator overloads."""
    v1 = Vec2(1.0, 2.0)
    v2 = Vec2(3.0, 4.0)
    
    # Addition
    result = v1 + v2
    assert result.x == 4.0
    assert result.y == 6.0
    
    # Subtraction
    result = v2 - v1
    assert result.x == 2.0
    assert result.y == 2.0
    
    # Scalar multiplication
    result = v1 * 2.0
    assert result.x == 2.0
    assert result.y == 4.0
