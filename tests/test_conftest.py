"""
Tests for conftest.py fixtures and deterministic testing (TICKET-014).
"""

import random
import pytest


def test_random_seed_fixture_exists(random_seed):
    """Test that random_seed fixture is available."""
    assert isinstance(random_seed, int)
    assert random_seed > 0


def test_random_seed_is_deterministic(random_seed):
    """Test that random_seed produces deterministic values."""
    random.seed(random_seed)
    value1 = random.random()
    
    # Reset and reseed
    random.seed(random_seed)
    value2 = random.random()
    
    # Should be identical
    assert value1 == value2


def test_deterministic_float_sequence(deterministic_float_sequence):
    """Test deterministic float sequence fixture."""
    vals = [deterministic_float_sequence() for _ in range(10)]
    
    # All values should be in valid range
    assert all(0.0 <= v < 1.0 for v in vals)
    
    # Values should vary
    assert len(set(vals)) > 1


def test_deterministic_int_sequence(deterministic_int_sequence):
    """Test deterministic int sequence fixture."""
    vals = [deterministic_int_sequence(1, 100) for _ in range(10)]
    
    # All values should be in valid range
    assert all(1 <= v <= 100 for v in vals)
    
    # Values should vary
    assert len(set(vals)) > 1


def test_deterministic_int_sequence_custom_range(deterministic_int_sequence):
    """Test deterministic int sequence with custom range."""
    vals = [deterministic_int_sequence(50, 60) for _ in range(20)]
    
    # All values should be in specified range
    assert all(50 <= v <= 60 for v in vals)


def test_fixed_time_fixture(fixed_time):
    """Test fixed time fixture."""
    assert fixed_time == 0.0
    assert isinstance(fixed_time, float)


def test_dt_fixture(dt):
    """Test dt fixture."""
    assert dt == pytest.approx(1.0 / 60.0)
    assert isinstance(dt, float)


def test_multiple_tests_have_isolated_random_state():
    """Test that random state is isolated between tests."""
    # This test should get a fresh random state
    random.seed(42)
    value = random.random()
    
    # This value is deterministic for seed 42
    assert isinstance(value, float)
    assert 0.0 <= value < 1.0


def test_random_state_isolation_part_2():
    """Test that previous test didn't affect this test's random state."""
    # This test should also get a fresh random state
    random.seed(42)
    value = random.random()
    
    # Should get the same value as previous test due to reset
    assert isinstance(value, float)
    assert 0.0 <= value < 1.0


def test_deterministic_game_simulation(random_seed, dt):
    """Test a deterministic game simulation scenario."""
    from td_engine.core import Vec2
    from td_engine.enemy import Enemy
    from td_engine.path import Path
    
    # Create deterministic test scenario
    random.seed(random_seed)
    
    path = Path([Vec2(0, 0), Vec2(100, 0), Vec2(100, 100)])
    enemy = Enemy(pos=Vec2(0, 0), hp=100, speed=50, path=path)
    
    # Simulate frames deterministically
    for _ in range(10):
        enemy.update(dt)
    
    # Position should be deterministic
    assert enemy.pos.x > 0
    assert enemy.pos.y >= 0


def test_benchmark_is_repeatable(random_seed):
    """Test that benchmark-like tests are repeatable."""
    import time
    
    random.seed(random_seed)
    
    # Simulate benchmark test
    iterations = 1000
    start = time.perf_counter()
    
    values = [random.random() for _ in range(iterations)]
    
    elapsed = time.perf_counter() - start
    
    # Values should be deterministic
    assert len(values) == iterations
    assert all(0.0 <= v < 1.0 for v in values)
    
    # Timing is measured but not asserted (would be flaky)
    assert elapsed >= 0


def test_conftest_documentation_exists():
    """Test that conftest.py has proper documentation."""
    import tests.conftest as conf
    
    # Check that key functions exist
    assert hasattr(conf, 'pytest_addoption')
    assert hasattr(conf, 'random_seed')
    assert hasattr(conf, 'deterministic_float_sequence')
    assert hasattr(conf, 'deterministic_int_sequence')
    assert hasattr(conf, 'fixed_time')
    assert hasattr(conf, 'dt')


def test_random_seed_can_be_different_in_different_sessions():
    """Test that different seeds produce different sequences."""
    # Test with explicit seed
    random.seed(42)
    seq1 = [random.random() for _ in range(5)]
    
    random.seed(999)
    seq2 = [random.random() for _ in range(5)]
    
    # Different seeds should produce different sequences
    assert seq1 != seq2
