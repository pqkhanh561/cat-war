# Kingdom Rush TD Engine - Demo Guide

Welcome to the Kingdom Rush Tower Defense Engine demonstration! This guide shows you how to run and explore the engine's capabilities.

## 🎮 Available Demos

### 1. Kingdom Rush Demo (CLI)
**File:** `demo_kingdom_rush.py`

An interactive command-line simulation showcasing all major systems:
- ✅ Multi-lane pathfinding (3 lanes: left, center, right)
- ✅ Wave scheduler with 5 waves
- ✅ Enemy variety (grunts, runners, tanks, boss)
- ✅ Spell system (Meteor Strike, Arrow Volley)
- ✅ Lives and leak mechanics
- ✅ Real-time statistics

#### Run the Demo:

```bash
# Basic run (30 seconds, seed=42)
python demo_kingdom_rush.py

# Verbose mode (shows enemy spawns and positions)
python demo_kingdom_rush.py --verbose

# Custom duration
python demo_kingdom_rush.py --duration 60

# Different random seed
python demo_kingdom_rush.py --seed 123

# Combine options
python demo_kingdom_rush.py --verbose --duration 45 --seed 99
```

#### What You'll See:

```
================================================================================
                          KINGDOM RUSH TD ENGINE DEMO
================================================================================

🎲 Random Seed: 42
⏱️  Duration: 30.0s
📊 Mode: Normal

🎮 Starting simulation...

────────────────────────────────────────────────────────────────────────────────
⏱️  Time:   2.0s  |  ❤️  Lives: 20  |  💰 Gold:  500  |  🗡️  Score:     0
────────────────────────────────────────────────────────────────────────────────
👾 Enemies:   5 active  |  Spawned:   5  |  Killed:   0  |  Leaked:   0
🏰 Towers:  0 built  |  Spells cast:  0
```

### 2. Cat Defense (Arcade Game)
**File:** `src/td_engine/demo/cat_defense.py`

A playable arcade game with graphics (requires `arcade` library).

#### Run with Graphics:

```bash
python -m td_engine.demo.cat_defense
```

**Controls:**
- Arrow Keys: Move player left/right
- Mouse: Move player horizontally
- SPACE: Restart after game over

#### Run Headless (No Graphics):

```bash
python -m td_engine.demo.cat_defense --headless
```

### 3. Minimal Demo
**File:** `src/td_engine/demo/demo_minimal.py`

Simplest possible TD simulation (10 lines of code).

```bash
python -m td_engine.demo.demo_minimal
```

### 4. Projectiles Demo
**File:** `src/td_engine/demo/demo_projectiles.py`

Demonstrates projectile system and tower targeting.

```bash
python -m td_engine.demo.demo_projectiles
```

## 🧪 Run Tests

See all 287 tests in action:

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=td_engine

# Run specific test suites
pytest tests/test_waves.py -v
pytest tests/test_kingdom_rush_integration.py -v

# Run benchmarks
pytest tests/test_benchmark.py -v
```

## 🛠️ Generate Procedural Waves

Use the wave builder CLI tool:

```bash
# Generate balanced wave with budget=100
python tools/wave_builder.py --budget 100 --output waves.json

# High difficulty waves
python tools/wave_builder.py --budget 200 --difficulty 2.0 --seed 42

# Custom wave count
python tools/wave_builder.py --budget 150 --min-waves 5 --max-waves 15
```

## 📊 Performance Benchmarks

From the integration tests:

| Scenario | Performance Target | Result |
|----------|-------------------|--------|
| 100 enemies | < 16.67ms/frame (60 FPS) | ✅ PASS |
| 10 towers + 100 enemies | < 33ms/frame (30 FPS) | ✅ PASS |
| 100 towers + 1000 enemies | < 50ms/frame (20 FPS) | ✅ PASS |

## 🎯 Engine Features Demonstrated

### Wave System
- ✅ JSON-based wave definitions
- ✅ Multi-lane spawning
- ✅ Timed events with spacing
- ✅ Boss waves
- ✅ Deterministic with seeds

### Combat System
- ✅ Tower targeting (Closest, First)
- ✅ Projectile system (straight, explosive)
- ✅ Damage application
- ✅ Enemy health tracking

### Hero System
- ✅ XP and leveling
- ✅ Hero abilities
- ✅ Position and movement
- ✅ Cooldown management

### Spell System
- ✅ Area-of-effect damage (Meteor)
- ✅ Multi-target attacks (Arrow Volley)
- ✅ Buff/debuff (Reinforce)
- ✅ Gold costs and cooldowns

### Map System
- ✅ Multiple lanes/paths
- ✅ Build pads with restrictions
- ✅ Tower placement rules
- ✅ JSON-based map definitions

### Economy
- ✅ Gold earning and spending
- ✅ Tower costs
- ✅ Upgrade costs
- ✅ Wallet system with events

### Game Over Conditions
- ✅ Lives system
- ✅ Enemy leak detection
- ✅ Victory/defeat states
- ✅ Score tracking

## 🔧 Extending the Demo

Want to modify the Kingdom Rush demo? Edit `demo_kingdom_rush.py`:

### Add More Waves

```python
def create_demo_waves() -> list[SpawnEvent]:
    return [
        # Your custom waves here
        SpawnEvent(t=0.0, enemy_type="grunt", count=10, spacing=0.5, lane="center"),
        SpawnEvent(t=5.0, enemy_type="boss", count=1, spacing=0.0, lane="left"),
        # ...
    ]
```

### Customize Enemy Stats

```python
enemy_stats = {
    "grunt": (50, 80),      # (hp, speed)
    "runner": (30, 150),
    "tank": (200, 40),
    "boss": (1000, 60),     # Make boss harder!
    "swarm": (20, 100),     # Add new type
}
```

### Change Map Layout

```python
def create_demo_map() -> Map:
    # Add more lanes, different waypoints
    path = Path([Vec2(0, 300), Vec2(200, 250), Vec2(600, 350), Vec2(800, 300)])
    # ...
```

## 📈 Test Coverage

Current test suite: **287 tests, 100% passing**

| Module | Tests | Coverage |
|--------|-------|----------|
| Abilities | 18 | Complete |
| Hero System | 18 | Complete |
| Wave Scheduler | 15 | Complete |
| Map & Lanes | 16 | Complete |
| Shop & Commands | 16 | Complete |
| Tower Upgrades | 18 | Complete |
| Projectiles | 6 | Complete |
| Spatial Index | 5 | Complete |
| Integration | 13 | Complete |
| **TOTAL** | **287** | **100%** |

## 🎓 Learning Path

1. **Start Simple:** Run `demo_minimal.py` to see basic TD loop
2. **Add Complexity:** Run `demo_projectiles.py` for towers and targeting
3. **Full Game:** Try `cat_defense.py` for complete game experience
4. **Kingdom Rush:** Run `demo_kingdom_rush.py` to see all systems together
5. **Explore Code:** Check the tests to understand each system
6. **Customize:** Modify demos to create your own game!

## 🐛 Troubleshooting

**Q: Import errors when running demos**
```bash
# Make sure you're in the project root
cd cat_defense

# Install in editable mode
pip install -e .
```

**Q: Arcade not found for Cat Defense**
```bash
# Install arcade
pip install arcade

# Or run in headless mode
python -m td_engine.demo.cat_defense --headless
```

**Q: Demo runs too fast/slow**
```bash
# Adjust duration
python demo_kingdom_rush.py --duration 60
```

## 🚀 Next Steps

Want to build your own game? Check out:
- `tests/test_kingdom_rush_integration.py` - Full integration examples
- `src/td_engine/` - Core engine modules
- `data/` - JSON configuration files
- `.github/copilot-instructions.md` - Implementation guide

Happy Tower Defending! 🏰⚔️
