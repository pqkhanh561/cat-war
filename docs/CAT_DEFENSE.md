# Cat Defense - Game Documentation

A simple falling enemies game built with Python Arcade, demonstrating how to use the TD Engine primitives for a complete game experience.

## Overview

**Cat Defense** is a simple arcade-style game where you control a player at the bottom of the screen, dodging falling enemies. Each enemy that reaches the bottom without hitting you gives you points. If an enemy collides with you, it's game over!

## Features

- **Simple Controls**: Arrow keys or mouse for movement
- **Progressive Difficulty**: Enemies fall at random speeds
- **Scoring System**: +10 points for each enemy that passes
- **Headless Mode**: Run without graphics for CI/testing
- **Deterministic**: Seeded random for reproducible gameplay
- **Fully Tested**: 19 unit tests for game logic

## Installation

The game requires Python 3.11+ and the Python Arcade library:

```bash
# Install Arcade
pip install arcade

# Or if using the conda environment
conda install -c conda-forge arcade
```

## Running the Game

### With Graphics (Arcade)

```bash
# Run with default settings
python -m td_engine.demo.cat_defense

# Run with specific seed
python -m td_engine.demo.cat_defense --seed=42
```

### Headless Mode (No Graphics)

Useful for CI/CD or debugging:

```bash
# Run headless for 10 seconds
python -m td_engine.demo.cat_defense --headless

# Run headless with custom duration and seed
python -m td_engine.demo.cat_defense --headless --duration=30 --seed=999
```

## Controls

| Control | Action |
|---------|--------|
| **Arrow Left** | Move player left |
| **Arrow Right** | Move player right |
| **Mouse** | Move player to mouse position (horizontal) |
| **SPACE** | Restart game (when game over) |

## Gameplay

### Objective

- **Dodge** falling red enemies
- **Score points** when enemies reach the bottom (+10 each)
- **Survive** as long as possible
- **Avoid collisions** - touching an enemy ends the game!

### Game Mechanics

1. **Player Movement**
   - Blue circle at bottom of screen
   - Moves horizontally (cannot go off-screen)
   - Controlled by arrow keys or mouse

2. **Enemies**
   - Red circles falling from top
   - Random spawn positions and speeds
   - Respawn at top when reaching bottom

3. **Scoring**
   - +10 points for each enemy that passes
   - Score displayed at top-left
   - Final score shown on game over

4. **Collision**
   - Circle-circle collision detection
   - Instant game over on contact
   - Press SPACE to restart

## Architecture

The game demonstrates clean separation of concerns:

### Model (`CatDefenseModel`)

- **Headless game logic** - No dependency on Arcade
- **Deterministic simulation** - Seeded random for reproducibility
- **Fully testable** - All logic can be unit tested

```python
from td_engine.demo.cat_defense import CatDefenseModel

# Create headless model
model = CatDefenseModel(width=800, height=600, seed=42)

# Update game state
model.update(1/60)  # 60 FPS

# Check game state
print(f"Score: {model.score}")
print(f"Game Over: {model.game_over}")
```

### View (`CatDefense`)

- **Arcade-based rendering** - Graphics and input handling
- **Wraps the model** - Calls model methods, displays state
- **Minimal logic** - All game rules in model

## Testing

The game includes comprehensive unit tests for all game mechanics:

```bash
# Run all cat defense tests
pytest tests/test_cat_defense.py -v

# Run specific test
pytest tests/test_cat_defense.py::test_collision_detection -v

# Run with coverage
pytest tests/test_cat_defense.py --cov=td_engine.demo.cat_defense
```

### Test Coverage

- ✅ Model initialization
- ✅ Player movement and boundary clamping
- ✅ Enemy spawning and movement
- ✅ Collision detection
- ✅ Score increment on enemy pass
- ✅ Game over on collision
- ✅ Restart functionality
- ✅ Deterministic behavior with seeds
- ✅ Keyboard and mouse controls

## Command-Line Options

```bash
python -m td_engine.demo.cat_defense [OPTIONS]

Options:
  --headless           Run in headless mode (no graphics)
  --seed INT          Random seed for reproducibility (default: 42)
  --duration FLOAT    Duration for headless mode in seconds (default: 10.0)
  -h, --help          Show help message
```

### Examples

```bash
# Play with graphics (default)
python -m td_engine.demo.cat_defense

# Test in CI (headless, 30 seconds)
python -m td_engine.demo.cat_defense --headless --duration=30

# Reproduce a specific game
python -m td_engine.demo.cat_defense --seed=12345

# Debug a specific scenario (headless)
python -m td_engine.demo.cat_defense --headless --seed=999 --duration=5
```

## Game Constants

You can modify these constants in `cat_defense.py` to adjust gameplay:

```python
SCREEN_WIDTH = 800          # Window width
SCREEN_HEIGHT = 600         # Window height
PLAYER_RADIUS = 24          # Player size
PLAYER_SPEED = 400          # Player movement speed
ENEMY_RADIUS = 18           # Enemy size
ENEMY_MIN_SPEED = 80        # Minimum enemy fall speed
ENEMY_MAX_SPEED = 200       # Maximum enemy fall speed
INITIAL_ENEMIES = 3         # Starting number of enemies
SCORE_PER_ENEMY = 10        # Points per passed enemy
```

## Development

### File Structure

```
src/td_engine/demo/
  └── cat_defense.py          # Main game file (model + view)

tests/
  └── test_cat_defense.py     # Unit tests (19 tests)

docs/
  └── CAT_DEFENSE.md          # This file
```

### Model-View Separation

The game follows a clean architecture:

1. **CatDefenseModel** - Pure game logic
   - No graphics dependencies
   - Deterministic updates
   - Testable in isolation

2. **CatDefense (Arcade Window)** - Presentation layer
   - Wraps the model
   - Handles rendering and input
   - Delegates logic to model

This allows:
- **Testing** without graphics
- **CI/CD** in headless mode
- **Replay** using seeds
- **Debugging** with deterministic behavior

## Troubleshooting

### Arcade Not Installed

```
Error: arcade not installed
```

**Solution**: Install Arcade
```bash
pip install arcade
```

Or run in headless mode:
```bash
python -m td_engine.demo.cat_defense --headless
```

### Game Too Easy/Hard

Adjust enemy speeds in `cat_defense.py`:

```python
ENEMY_MIN_SPEED = 100  # Increase for harder
ENEMY_MAX_SPEED = 300  # Increase for harder
```

### Window Not Appearing

Make sure you're not in headless mode:

```bash
# Wrong (headless)
python -m td_engine.demo.cat_defense --headless

# Correct (with graphics)
python -m td_engine.demo.cat_defense
```

## Future Enhancements

Possible improvements:

- [ ] Power-ups (shields, slow-motion)
- [ ] Multiple enemy types
- [ ] Difficulty levels
- [ ] High score persistence
- [ ] Sound effects
- [ ] Particle effects
- [ ] Boss enemies
- [ ] Multiple lives system

## Credits

Built with:
- **Python Arcade** - Graphics and input handling
- **TD Engine** - Core primitives (Vec2, testing utilities)
- **pytest** - Unit testing framework

## License

Part of the TD Engine demonstration project.
