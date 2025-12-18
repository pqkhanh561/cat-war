# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**TD Engine** is a headless, deterministic tower defense game engine built in Python 3.11+ following SOLID principles. It separates game logic (model) from visualization (view), enabling unit testing without graphics dependencies, multiple rendering implementations, and deterministic replays.

## Key Commands

### Development Setup
```bash
# Install in development mode with test dependencies
python -m pip install -e .[dev]
```

### Running Tests
```bash
# Run all tests
pytest

# Run with verbose output
pytest -v

# Run specific test file
pytest tests/test_enemy.py -v

# Run with specific seed for deterministic testing
pytest --seed=42

# Run tests with coverage
pytest --cov=td_engine
```

### Running Demos
```bash
# Minimal demo (basic tower-enemy interaction)
python src/td_engine/demo/demo_minimal.py

# Projectiles demo (archer vs cannon)
python src/td_engine/demo/demo_projectiles.py

# Cat Defense game (with graphics)
python -m td_engine.demo.cat_defense

# Cat Defense headless mode (for CI/testing)
python -m td_engine.demo.cat_defense --headless --duration=10

# Kingdom Rush visual demo
python -m td_engine.demo.kingdom_rush_visual --level 0

# Kingdom Rush CLI demo
python demo_kingdom_rush.py --verbose --duration 60 --seed 42
```

### Type Checking
```bash
# Run mypy for static type analysis
mypy src/td_engine
```

### Running a Single Test
```bash
# Run specific test by name
pytest tests/test_enemy.py::test_enemy_takes_damage -v

# Run all tests in a class
pytest tests/test_waves.py::TestWaveScheduler -v
```

## Architecture

### Core Design Principles

1. **Headless Architecture**: All game logic is in `src/td_engine/` with zero rendering dependencies. Graphics code lives only in `src/td_engine/demo/`.

2. **Deterministic Simulation**: The engine produces identical results given the same initial state and inputs. This is critical for testing, replays, and multiplayer.
   - All randomness uses `IRng` protocol with seeded `random.Random`
   - Update order is consistent: enemies → towers → projectiles
   - Events are delivered synchronously in subscription order
   - Never use `time.time()` or `datetime.now()` in simulation code

3. **Event-Driven Design**: Components communicate via `EventBus` for loose coupling. Subscribers react to events without direct dependencies on emitters.

4. **Protocol-Based Design**: Uses Python protocols (PEP 544) instead of inheritance for type contracts. Key protocols in [core.py](src/td_engine/core.py):
   - `IUpdatable`: Objects with `update(dt)` method
   - `IDamageable`: Objects that can take damage
   - `ITargetable`: Entities targetable by towers
   - `ISpatialIndex`: Spatial query structures
   - `IProjectileFactory`: Projectile creation
   - `IRng`: Random number generation

### Component Overview

- **[world.py](src/td_engine/world.py)**: `GameModel` - Main simulation loop managing entities, lives, and game state
- **[events.py](src/td_engine/events.py)**: `EventBus` - Pub-sub system for decoupled communication. All events should use versioned payloads.
- **[enemy.py](src/td_engine/enemy.py)**: `Enemy` - Pathfinding entities with HP, damage handling, and leak detection
- **[tower.py](src/td_engine/tower.py)**: `Tower` - Targeting and firing system with cooldowns
- **[projectiles.py](src/td_engine/projectiles.py)**: Projectile types (straight-line, explosive/AoE)
- **[path.py](src/td_engine/path.py)**: `Path` - Waypoint-based paths for enemy movement
- **[spatial.py](src/td_engine/spatial.py)**: Spatial indexing for efficient enemy queries (naive and grid implementations)
- **[targeting.py](src/td_engine/targeting.py)**: Targeting strategies (Closest, First)
- **[wallet.py](src/td_engine/wallet.py)**: Economy system tracking gold from enemy kills
- **[waves.py](src/td_engine/waves.py)**: `WaveScheduler` - JSON-based timed enemy spawning with multiple lanes
- **[map.py](src/td_engine/map.py)**: `Map` - Multi-lane pathfinding and build pad definitions
- **[shop.py](src/td_engine/shop.py)**: Build/upgrade/sell commands for towers
- **[upgrades.py](src/td_engine/upgrades.py)**: Tower upgrade trees with stat deltas and prerequisites
- **[hero.py](src/td_engine/hero.py)**: `Hero` - XP, leveling, and abilities
- **[abilities.py](src/td_engine/abilities.py)**: Player spells (Meteor Strike, Arrow Volley, etc.)
- **[status.py](src/td_engine/status.py)**: Status effects (slow, damage-over-time) with composition pattern
- **[sprite_loader.py](src/td_engine/sprite_loader.py)**: Sprite atlas loading for visual demos (texture packing .plist format)

### Data-Driven Design

The engine loads game content from JSON files in `data/`:
- **`data/enemies/`**: Enemy definitions (HP, speed, bounty)
- **`data/towers/`**: Tower definitions (range, damage, fire rate, cost)
- **`data/maps/`**: Map layouts with lanes and build pads
- **`data/waves/`**: Wave schedules with timed spawn events

### Update Loop Order

The `GameModel.update(dt)` method processes entities in this order:
1. Update all enemies
2. Check for leaked enemies (reached end of path)
3. Clean up dead/leaked enemies
4. Rebuild spatial indices with remaining enemies
5. Update towers (target selection and firing)
6. Update dynamics (projectiles)
7. Clean up done dynamics

This order ensures spatial indices are consistent before tower targeting.

## Testing Philosophy

- **Deterministic Testing**: All tests use seeded randomness via `conftest.py` fixtures. Tests should produce identical results across runs.
- **Headless Tests**: No graphics dependencies in tests. All gameplay logic is testable without Arcade.
- **Test Fixtures** (from [conftest.py](tests/conftest.py)):
  - `random_seed`: Session-scoped seed (default 42, override with `--seed` or `PYTEST_RANDOM_SEED`)
  - `deterministic_float_sequence`: Reproducible float sequences
  - `deterministic_int_sequence`: Reproducible integer sequences
  - `fixed_time`: Fixed time value for time-dependent tests
  - `dt`: Standard delta time (1/60s @ 60 FPS)

- **Test Coverage**: 287 tests covering all major systems. New features must include unit tests.

## Kingdom Rush Implementation Guide

The codebase follows a Kingdom Rush-style tower defense implementation plan from [.github/copilot-instructions.md](.github/copilot-instructions.md). Key constraints:

- **Event Payloads**: All events must include `topic`, `version`, `timestamp`, `seed`, `data` fields
- **One Ticket = One PR**: Each feature should be implemented atomically with tests
- **Deterministic Randomness**: Always use `IRng` protocol or seeded `random.Random`
- **SOLID Compliance**: Composition over inheritance, small focused classes

## Common Patterns

### Adding a New Enemy Type
1. Create JSON definition in `data/enemies/my_enemy.json` with stats
2. Add sprite mapping in `sprite_loader.py` if using visual demo
3. Reference enemy type in wave JSON files

### Adding a New Tower
1. Create JSON in `data/towers/my_tower.json` with base stats and upgrades
2. No code changes needed - towers are data-driven
3. Add to map's build pad `allowed` types if restricted

### Adding a New Spell/Ability
1. Create class in `abilities.py` implementing `activate(world, origin, **kwargs)`
2. Emit `spell.cast.v1` event on activation
3. Add to available spells list in demo/game

### Emitting Events
```python
# Use versioned event payloads
import time
payload = {
    "topic": "my.event.v1",
    "version": "1.0.0",
    "timestamp": int(time.time() * 1000),
    "seed": getattr(self, 'seed', None),
    "data": {
        # Your event-specific data
    }
}
bus.emit("my.event.v1", payload)
```

### Using Spatial Indices
Towers have a `space` attribute that queries enemies:
```python
candidates = list(tower.space.query_circle(tower.pos, tower.range))
```
Spatial indices are rebuilt each frame after enemy cleanup.

## Important Constraints

- **No Graphics in Engine**: Keep rendering code in `src/td_engine/demo/` only
- **No Time Dependencies**: Never use `time.time()` in simulation - use game time from update loop
- **Deterministic Order**: Maintain consistent update and event delivery order
- **Composition Over Inheritance**: Prefer protocols and composition patterns
- **Small Methods**: Keep methods focused (SOLID single responsibility)
- **Event-Driven Communication**: Use `EventBus` for cross-system communication, not direct method calls

## Performance Targets

From integration tests:
- 100 enemies: < 16.67ms/frame (60 FPS)
- 10 towers + 100 enemies: < 33ms/frame (30 FPS)
- 100 towers + 1000 enemies: < 50ms/frame (20 FPS)

## Debugging Tips

1. **Flaky Tests**: If a test fails intermittently, check for non-deterministic behavior
   - Reproduce with seed: `pytest --seed=X path/to/test.py::test_name`
   - Use deterministic fixtures from `conftest.py`

2. **Event Debugging**: Subscribe to events with debug handlers:
   ```python
   bus.on("enemy.died", lambda e: print(f"Enemy died: {e}"))
   ```

3. **Spatial Index Issues**: Ensure spatial index is rebuilt after enemy list changes

4. **Projectile Not Hitting**: Check update order - projectiles update after towers fire

## Code Style

- Use type hints on function signatures
- Prefer dataclasses with `slots=True` for data containers
- Use `Vec2` for positions (from [core.py](src/td_engine/core.py))
- Keep imports organized: stdlib → third-party → local
- Write docstrings for public APIs
