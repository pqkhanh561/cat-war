"""
Pytest configuration and fixtures for deterministic testing (TICKET-014).

This module provides:
- Deterministic random seed management
- Test isolation utilities
- Common fixtures for reproducible tests

Usage:
    # Run with specific seed:
    pytest --seed=42
    
    # Run with environment variable:
    PYTEST_RANDOM_SEED=42 pytest
    
    # Default seed (from pytest config or auto-generated):
    pytest
"""

import random
import os
import pytest


def pytest_addoption(parser):
    """Add custom command-line options for deterministic testing."""
    parser.addoption(
        "--seed",
        action="store",
        default=None,
        type=int,
        help="Random seed for deterministic test execution"
    )


@pytest.fixture(scope="session")
def random_seed(request):
    """
    Provide a deterministic random seed for the test session.
    
    Priority order:
    1. --seed CLI argument
    2. PYTEST_RANDOM_SEED environment variable
    3. Default seed: 42
    
    Returns:
        int: The random seed to use
    
    Example:
        def test_with_randomness(random_seed):
            random.seed(random_seed)
            # Test code that uses random values
    """
    # Check CLI argument first
    seed = request.config.getoption("--seed")
    
    # Check environment variable
    if seed is None:
        env_seed = os.environ.get("PYTEST_RANDOM_SEED")
        if env_seed is not None:
            try:
                seed = int(env_seed)
            except ValueError:
                pytest.fail(f"Invalid PYTEST_RANDOM_SEED value: {env_seed}")
    
    # Use default seed
    if seed is None:
        seed = 42
    
    # Set global random seed for reproducibility
    random.seed(seed)
    
    # Print seed for debugging
    print(f"\n[Deterministic Testing] Using random seed: {seed}")
    
    return seed


@pytest.fixture(autouse=True)
def reset_random_state(random_seed):
    """
    Reset random state before each test for isolation.
    
    This fixture runs automatically for every test to ensure
    tests don't interfere with each other's random state.
    """
    random.seed(random_seed)
    yield
    # Cleanup after test (optional)


@pytest.fixture
def deterministic_float_sequence(random_seed):
    """
    Provide a deterministic sequence of floats for testing.
    
    Returns:
        callable: Function that returns next float in [0, 1)
    
    Example:
        def test_something(deterministic_float_sequence):
            val1 = deterministic_float_sequence()
            val2 = deterministic_float_sequence()
            assert val1 != val2  # Different values
            # But sequence is deterministic across runs
    """
    rng = random.Random(random_seed)
    
    def get_next():
        return rng.random()
    
    return get_next


@pytest.fixture
def deterministic_int_sequence(random_seed):
    """
    Provide a deterministic sequence of integers for testing.
    
    Args:
        min_val: Minimum value (inclusive)
        max_val: Maximum value (inclusive)
    
    Returns:
        callable: Function that returns next int in range
    
    Example:
        def test_something(deterministic_int_sequence):
            val = deterministic_int_sequence(1, 100)
            assert 1 <= val <= 100
    """
    rng = random.Random(random_seed)
    
    def get_next(min_val=0, max_val=100):
        return rng.randint(min_val, max_val)
    
    return get_next


@pytest.fixture
def fixed_time():
    """
    Provide a fixed time value for time-dependent tests.
    
    Returns:
        float: Fixed time in seconds (for testing)
    
    Example:
        def test_timing(fixed_time):
            assert fixed_time == 0.0
            # Use this instead of time.time() for determinism
    """
    return 0.0


@pytest.fixture
def dt():
    """
    Provide a standard delta time for physics tests.
    
    Returns:
        float: Delta time in seconds (1/60 = ~0.0167)
    
    Example:
        def test_movement(dt):
            position += velocity * dt
    """
    return 1.0 / 60.0  # 60 FPS


# Documentation for CI/CD integration
"""
CI/CD Integration Guide (TICKET-014)
=====================================

To ensure deterministic test execution in CI/CD:

1. GitHub Actions (.github/workflows/test.yml):
   ```yaml
   - name: Run tests with fixed seed
     run: pytest --seed=12345
     env:
       PYTEST_RANDOM_SEED: 12345
   ```

2. GitLab CI (.gitlab-ci.yml):
   ```yaml
   test:
     script:
       - pytest --seed=12345
     variables:
       PYTEST_RANDOM_SEED: "12345"
   ```

3. Jenkins (Jenkinsfile):
   ```groovy
   stage('Test') {
       steps {
           sh 'PYTEST_RANDOM_SEED=12345 pytest --seed=12345'
       }
   }
   ```

4. Local development:
   ```bash
   # Run with specific seed
   pytest --seed=42
   
   # Run with environment variable
   export PYTEST_RANDOM_SEED=42
   pytest
   
   # Default (uses seed=42)
   pytest
   ```

Flaky Test Detection
====================

If a test fails intermittently:

1. Identify the failing seed:
   - Check test output for "Using random seed: X"
   
2. Reproduce the failure:
   ```bash
   pytest --seed=X path/to/test.py::test_name
   ```
   
3. Fix the test:
   - Remove non-deterministic behavior
   - Use fixtures like deterministic_float_sequence
   - Avoid time.time(), use fixed_time fixture
   - Avoid os.urandom(), use random.Random(seed)

4. Verify fix:
   ```bash
   # Run with multiple seeds
   for seed in 42 123 456 789; do
       pytest --seed=$seed || exit 1
   done
   ```

Best Practices
==============

1. Always use fixtures for randomness:
   ✓ random_seed, deterministic_float_sequence, deterministic_int_sequence
   ✗ random.random(), random.randint()

2. Avoid system time in tests:
   ✓ fixed_time fixture, dt fixture
   ✗ time.time(), datetime.now()

3. Mock external dependencies:
   ✓ Use unittest.mock for network calls, file I/O
   ✗ Real network requests, real file system

4. Test with multiple seeds:
   ✓ Run suite with different seeds to catch edge cases
   ✗ Only test with default seed

5. Document non-deterministic tests:
   ✓ Mark with @pytest.mark.slow or skip in CI
   ✗ Let them fail randomly
"""
