# TD Engine - Headless Tower Defense Engine

A deterministic, headless tower defense engine built in Python following SOLID principles. Separates game logic (model) from visualization (view) for maximum flexibility and testability.

## Features

- **Headless Architecture**: Pure game logic with no rendering dependencies
- **Event-Driven Design**: Event bus for loosely coupled components
- **Deterministic Simulation**: Perfect for testing, replays, and networked games
- **Pluggable Components**: Strategy pattern for targeting, spatial indexing, projectiles
- **Type-Safe**: Uses Python protocols and type hints
- **Well-Tested**: Comprehensive test suite with pytest

## Core Components

- **Enemy**: Pathfinding entities with HP and damage handling
- **Tower**: Targeting and firing system with cooldowns
- **Projectiles**: Straight-line and explosive (AoE) projectiles
- **Spatial Index**: Efficient enemy querying (with naive implementation for baseline)
- **Event Bus**: Synchronous pub-sub for decoupled communication
- **Wallet**: Economy system tracking gold from enemy kills
- **GameModel**: Main simulation loop with entity lifecycle management

## Prerequisites

- Python 3.11 or higher
- pip

## Installation

1. Clone the repository:
```bash
git clone <repo-url>
cd cat_defense
```

2. Install in development mode:
```bash
python -m pip install -e .[dev]
```

This installs the package with dev dependencies (pytest, mypy).

## Running Demos

The engine includes several demo applications:

### Cat Defense (Playable Game) 🎮

A fun, playable falling enemies game with Arcade graphics:

```bash
python -m td_engine.demo.cat_defense
```

**Controls**: Arrow keys or mouse to move, SPACE to restart.

**Headless mode** (no graphics, for CI/testing):
```bash
python -m td_engine.demo.cat_defense --headless --duration=10
```

See [docs/CAT_DEFENSE.md](docs/CAT_DEFENSE.md) for full documentation.

### Minimal Demo
```bash
python src/td_engine/demo/demo_minimal.py
```

Shows basic tower-enemy interaction with a single tower and enemy.

### Projectiles Demo
```bash
python src/td_engine/demo/demo_projectiles.py
```

Demonstrates both archer (single-target) and cannon (AoE) towers against multiple enemies.

Expected output:
```
=== Projectiles Demo: Archer vs Cannon ===

Starting simulation with 5 enemies...
  Archer: fast single-target (3 shots/sec, 30 dmg)
  Cannon: slow AoE (0.5 shots/sec, 40 dmg, radius 40)

t=3.0s: 4 enemies, $15.0 gold, 1 projectiles
t=6.0s: 1 enemies, $60.0 gold, 2 projectiles

=== Final Results (t=6.30s) ===
  Remaining enemies: 0
  Wallet gold: $75.0
  Kills: 5

✓ Victory! All enemies defeated!
```

## Running Tests

Run all tests:
```bash
pytest -q
```

Run with verbose output:
```bash
pytest -v
```

Run specific test file:
```bash
pytest tests/test_enemy.py -v
```

## Project Structure

```
cat_defense/
├── src/td_engine/          # Main engine package
│   ├── __init__.py
│   ├── core.py            # Vec2, protocols (IUpdatable, IDamageable)
│   ├── events.py          # Event bus
│   ├── world.py           # GameModel (main simulation loop)
│   ├── enemy.py           # Enemy entity
│   ├── tower.py           # Tower entity
│   ├── projectiles.py     # Projectile types
│   ├── factories.py       # Projectile factories
│   ├── spatial.py         # Spatial indexing
│   ├── targeting.py       # Targeting strategies
│   ├── wallet.py          # Economy system
│   └── demo/              # Demo scripts
│       ├── demo_minimal.py
│       └── demo_projectiles.py
├── tests/                 # Test suite
│   ├── test_core.py
│   ├── test_events.py
│   ├── test_enemy.py
│   ├── test_world.py
│   ├── test_spatial.py
│   ├── test_targeting.py
│   ├── test_tower.py
│   └── test_projectiles.py
├── pyproject.toml         # Package configuration
├── .gitignore
└── README.md
```

## Architecture

### Model-View Separation

The engine is **headless** - it contains zero rendering code. This enables:
- Unit testing without graphics dependencies
- Multiple view implementations (2D, 3D, ASCII, web)
- Deterministic replays and serialization
- Easy networked multiplayer

### SOLID Principles

- **Single Responsibility**: Each module has one clear purpose
- **Open/Closed**: Extend behavior via strategies (targeting, factories)
- **Liskov Substitution**: Protocols define contracts
- **Interface Segregation**: Small, focused protocols
- **Dependency Inversion**: Components depend on abstractions (protocols)

### Event-Driven Design

The `EventBus` enables loose coupling:
```python
# Enemy death triggers event
enemy.on_death = lambda e: bus.emit("enemy.died", e)

# Wallet reacts to event (no direct Enemy dependency)
wallet = Wallet(bus)  # Subscribes internally
```

## Determinism & Reproducibility

The engine is **fully deterministic** when no external randomness is used. Given the same initial state and inputs, simulations will produce identical results every time.

### Why Determinism Matters

- **Testing**: Assert exact expected outcomes in tests
- **Debugging**: Reproduce bugs reliably with fixed seeds
- **Replays**: Record inputs, replay exact game
- **Multiplayer**: Lock-step networking with replay/rewind

### Deterministic Properties

1. **Update Order**: Entities update in consistent order (enemies → towers → projectiles)
2. **Event Delivery**: Events delivered synchronously in subscription order
3. **Float Precision**: Same float operations produce same results
4. **No Hidden State**: All state is explicit and inspectable

### Using Random Numbers

Currently, the engine does not use random numbers. If you need randomness:

#### Pattern 1: Explicit RNG with Seed

```python
import random

# Set seed for reproducible "randomness"
rng = random.Random(42)

# Use rng for all random operations
damage = rng.uniform(25, 35)
hit = rng.random() < 0.8  # 80% hit chance
```

#### Pattern 2: RNG Protocol (Future)

```python
from typing import Protocol

class IRng(Protocol):
    """Protocol for random number generation."""
    def random(self) -> float:
        """Return random float in [0, 1)."""
        ...
    
    def randint(self, a: int, b: int) -> int:
        """Return random int in [a, b]."""
        ...

# Usage
rng = random.Random(seed=12345)
tower = Tower(..., rng=rng)
```

### Recording & Replay Example

```python
# Record inputs and seed
recording = {
    "seed": 42,
    "initial_state": serialize_world(world),
    "inputs": [
        {"t": 1.5, "action": "spawn_enemy", "pos": [10, 0]},
        {"t": 3.0, "action": "build_tower", "pos": [50, 50]},
    ]
}

# Replay: reconstruct world, apply inputs at same times
world = deserialize_world(recording["initial_state"])
random.seed(recording["seed"])
for input in recording["inputs"]:
    world.update_until(input["t"])
    apply_input(world, input)
```

### Testing Determinism

```python
def test_deterministic_simulation():
    """Verify two runs produce identical results."""
    # Run 1
    world1 = create_world(seed=42)
    for _ in range(100):
        world1.update(0.1)
    state1 = capture_state(world1)
    
    # Run 2
    world2 = create_world(seed=42)
    for _ in range(100):
        world2.update(0.1)
    state2 = capture_state(world2)
    
    assert state1 == state2  # Exact match
```

### Caveats

- **System Time**: Don't use `time.time()` or `datetime.now()` in simulation
- **Hash Randomization**: Python dict/set iteration order varies by default (use Python 3.7+ for insertion order)
- **Float Precision**: Cross-platform may differ slightly; use tolerances in tests

## Deterministic Testing (TICKET-014)

The test suite is designed for deterministic, reproducible execution to prevent flaky tests.

### Running Tests with Fixed Seed

```bash
# Use default seed (42)
pytest

# Use specific seed
pytest --seed=12345

# Use environment variable
PYTEST_RANDOM_SEED=12345 pytest

# Run with verbose output
pytest -v --seed=42
```

### Available Test Fixtures

The `conftest.py` provides fixtures for deterministic testing:

- **`random_seed`**: Session-scoped random seed
- **`deterministic_float_sequence`**: Reproducible float sequences
- **`deterministic_int_sequence`**: Reproducible integer sequences
- **`fixed_time`**: Fixed time value for time-dependent tests
- **`dt`**: Standard delta time (1/60s @ 60 FPS)

### Example Usage

```python
def test_with_randomness(random_seed):
    """Test using deterministic randomness."""
    import random
    random.seed(random_seed)
    value = random.random()
    # This value will be the same across test runs with same seed
    assert 0.0 <= value < 1.0

def test_with_float_sequence(deterministic_float_sequence):
    """Test with deterministic float sequence."""
    val1 = deterministic_float_sequence()
    val2 = deterministic_float_sequence()
    # Different values but deterministic sequence
    assert val1 != val2
```

### Debugging Flaky Tests

If a test fails intermittently:

1. Check the seed from test output: `Using random seed: X`
2. Reproduce: `pytest --seed=X path/to/test.py::test_name`
3. Fix non-deterministic behavior (avoid `time.time()`, use fixtures)
4. Verify: Test with multiple seeds

```bash
for seed in 42 123 456 789; do
    pytest --seed=$seed || exit 1
done
```

### CI/CD Integration

For GitHub Actions, GitLab CI, or Jenkins:

```yaml
# .github/workflows/test.yml
- name: Run tests
  run: pytest --seed=12345
  env:
    PYTEST_RANDOM_SEED: 12345
```

See `tests/conftest.py` for detailed documentation.

## Type Checking (Optional)

Run mypy for static type analysis:
```bash
mypy src/td_engine
```

## Extending the Engine

### Add New Projectile Type

1. Create class implementing `update(dt)` and `done` property
2. Create factory in `factories.py`
3. Wire to tower via dependency injection

### Add New Targeting Strategy

1. Implement `pick(origin, radius, candidates)` method
2. Use with tower: `Tower(..., targeter=YourStrategy())`

### Add New Spatial Index

1. Implement `query_circle(center, radius)` method
2. Swap in: `space = YourSpatialIndex(world.enemies)`

## Future Enhancements

- **Uniform Grid Spatial Index**: O(1) queries instead of O(n)
- **Status Effects**: Slow, stun, DOT with composition
- **Wave Scheduler**: JSON-based wave definitions
- **Arcade View**: Sprite-based visualization layer
- **Save/Load**: Serialize game state to JSON

## Development Guidelines

- Keep methods small and focused
- Write tests for new features
- Use composition over inheritance
- Follow existing code patterns
- Run tests before committing

## Built With

- Python 3.11+
- pytest (testing)
- mypy (optional type checking)

## License

This is a demonstration project for learning SOLID principles and game architecture.
