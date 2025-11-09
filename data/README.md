# Game Data - Converted from Assets

This folder contains game data converted from the original XML/plist assets into JSON format compatible with the TD Engine.

## 📁 Folder Structure

```
data/
├── enemies/       48 enemy definitions
├── towers/        20 tower definitions  
├── maps/          13 level maps (level0-12)
└── waves/         13 wave schedules (level0-12)
```

## 🦹 Enemies

**48 enemy types** converted from `assets/data/game/creep.xml`

### Enemy Format

```json
{
  "id": "grunt",
  "display_name": "小怪兽1",
  "hp": 100,
  "speed": 100,
  "defense": 100,
  "magic_defense": 100,
  "lives_lost": 1,
  "gold_reward": 10,
  "note": "注：此货小菜一"
}
```

### Available Enemies

- `grunt` (小怪兽1) - Basic enemy, easy
- `runner` (小怪兽2) - Fast moving
- `zombie_spawner` (小怪兽3) - Spawns zombies on death
- `scout` (小怪兽4) - Light unit
- `soldier` (小怪兽5) - Medium unit
- `warrior` (小怪兽6) - Stronger unit
- `berserker` (小怪兽7) - Heavy damage
- `shaman` (小怪兽8) - Magic unit
- `wolf_rider` (小怪兽9) - Fast mounted unit
- `giant` (小怪兽10) - Boss unit
- ... and 38 more!

## 🏰 Towers

**20 tower types** converted from `assets/data/game/tower.xml`

### Tower Format

```json
{
  "id": "archer_basic",
  "display_name": "初级箭塔",
  "cost": 100,
  "stats": {
    "range": 90,
    "damage": 6,
    "fire_rate": 1.0,
    "projectile_speed": 200
  },
  "upgrades": [],
  "note": "初级箭塔可以在远距离射杀别人"
}
```

### Available Towers

- `archer_basic` (初级箭塔) - Basic archer tower
- `barracks_basic` (民兵) - Militia barracks
- `mage_basic` (魔法塔) - Magic tower
- `artillery_basic` (大炮) - Cannon tower
- `archer_medium` (中级箭塔) - Upgraded archer
- `barracks_medium` (步兵) - Infantry barracks
- ... and 14 more!

## 🗺️ Maps

**13 complete level maps** (level0 through level12) converted from `assets/data/levels/level[N]_paths.plist`

### Map Format

```json
{
  "name": "锤头要塞",
  "level_id": 0,
  "initial_gold": 500,
  "initial_lives": 20,
  "lanes": {
    "center_0": {
      "waypoints": [[1079.8, 383.9], [935.8, 384.9], ...]
    },
    "left_1": {
      "waypoints": [[1077.6, 407.6], [933.4, 407.6], ...]
    }
  },
  "pads": []
}
```

### Level Summary

| Level | Name | Lanes | Initial Gold | Initial Lives |
|-------|------|-------|--------------|---------------|
| 0 | 锤头要塞 | 2 | 500 | 20 |
| 1 | Level 1 | 2 | 820 | 20 |
| 2 | Level 2 | 2 | 1300 | 20 |
| 3 | Level 3 | 2 | 900 | 20 |
| 4 | Level 4 | 3 | 1520 | 20 |
| 5 | Level 5 | 4 | 2520 | 20 |
| 6 | Level 6 | 4 | 9520 | 20 |
| 7 | Level 7 | 3 | 2520 | 20 |
| 8 | Level 8 | 5 | 9520 | 20 |
| 9 | Level 9 | 4 | 2520 | 20 |
| 10 | Level 10 | 2 | 9520 | 20 |
| 11 | Level 11 | 5 | 9520 | 20 |
| 12 | Level 12 | 5 | 9520 | 20 |

## 🌊 Waves

**13 wave schedules** for each level, converted from `assets/data/levels/level[N]_0_monsters.plist`

### Wave Format

```json
[
  {
    "t": 0.0,
    "spawn": "grunt",
    "count": 1,
    "spacing": 0.5,
    "lane": "center_0"
  },
  {
    "t": 2.0,
    "spawn": "runner",
    "count": 1,
    "spacing": 0.5,
    "lane": "left_1"
  }
]
```

### Wave Statistics

| Level | Wave Events | Starting Gold | Difficulty |
|-------|-------------|---------------|------------|
| 0 | 28 | 500 | Tutorial |
| 1 | 93 | 820 | Easy |
| 2 | 34 | 1300 | Easy |
| 3 | 107 | 900 | Medium |
| 4 | 116 | 1520 | Medium |
| 5 | 26 | 2520 | Medium |
| 6 | 34 | 9520 | Hard |
| 7 | 110 | 2520 | Medium |
| 8 | 34 | 9520 | Hard |
| 9 | 110 | 2520 | Medium |
| 10 | 34 | 9520 | Hard |
| 11 | 34 | 9520 | Hard |
| 12 | 34 | 9520 | Hard |

## 🔧 Conversion Process

All data was converted using the `tools/asset_converter.py` script:

```bash
# Convert all assets at once
python tools/asset_converter.py --all

# Or convert selectively
python tools/asset_converter.py --enemies
python tools/asset_converter.py --towers
python tools/asset_converter.py --level 0
```

### Conversion Mappings

**Enemy Stats:**
- `BloodValue` → `hp`
- `MovementSpeed` → `speed`
- `DefenseValue` → `defense`
- `MagicDefenseValue` → `magic_defense`
- `LifeNumber` → `lives_lost`
- Gold reward calculated: `max(5, hp // 20 + lives_lost * 5)`

**Tower Stats:**
- `AttackValue` → `damage`
- `AttackRange` → `range` (scaled × 10)
- `AttackSpeed` → `fire_rate` (converted from Chinese descriptors)
- Cost calculated: `100 + tower_id * 20`

**Attack Speed Conversion:**
- 一般 (Normal) → 1.0
- 快 (Fast) → 0.7
- 慢 (Slow) → 1.5
- 非常慢 (Very Slow) → 2.0
- 无 (None) → 0.0 (barracks)

**Path Conversion:**
- Original paths sampled every 20 points
- Converted from pixel coordinates
- Grouped into lanes (center, left, right, etc.)

## 🎮 Using Converted Data

### Load a Level

```python
from td_engine.map import Map
from td_engine.waves import WaveScheduler

# Load map
map_data = Map.load("data/maps/level0.json")

# Load waves
scheduler = WaveScheduler.load_from_json("data/waves/level0.json")
```

### Load Enemy/Tower Definitions

```python
import json

# Load enemy
with open("data/enemies/grunt.json") as f:
    enemy_data = json.load(f)

# Load tower
with open("data/towers/archer_basic.json") as f:
    tower_data = json.load(f)
```

## 📝 Notes

- **Language**: Original names are in Chinese, kept for authenticity
- **IDs**: English IDs generated for code compatibility
- **Upgrades**: Tower upgrade trees not included in original data
- **Build Pads**: Pad locations not extracted (would need sprite/level analysis)
- **Difficulty Modes**: Only "easy" difficulty (level[N]_0_monsters.plist) converted
  - Medium difficulty: level[N]_1_monsters.plist
  - Hard difficulty: level[N]_2_monsters.plist

## 🔄 Re-converting Data

If you need to re-convert from the original assets:

```bash
# Delete current data
Remove-Item -Path "data" -Recurse -Force

# Re-run converter
python tools/asset_converter.py --all

# Verify
pytest tests/
```

## 📊 Data Quality

- ✅ All enemy stats preserved
- ✅ All tower stats preserved
- ✅ 13 complete level paths
- ✅ 13 complete wave schedules
- ⚠️ Tower upgrades need manual definition
- ⚠️ Build pad locations need extraction
- ⚠️ Boss enemies need special abilities defined

---

**Source:** Original assets from `assets/` folder
**Converter:** `tools/asset_converter.py`
**Format:** JSON (TD Engine compatible)
**Date:** Converted automatically from XML/plist format
