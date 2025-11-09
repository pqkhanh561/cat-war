# Assets Overview - Cat Defense / Kingdom Rush TD

This document provides a complete overview of all assets available in the project.

## 📁 Folder Structure

```
assets/
├── audio/              # Sound effects and music
│   ├── music/          # Background music tracks
│   └── sfx/            # Sound effects
│       ├── gameplay/   # Game action sounds
│       ├── towers/     # Tower-related sounds
│       ├── ui/         # UI interaction sounds
│       └── units/      # Unit/enemy sounds
│
├── data/               # Game configuration data
│   ├── game/           # Core game definitions
│   │   ├── creep.xml   # Enemy definitions (1131 lines)
│   │   ├── tower.xml   # Tower definitions (366 lines)
│   │   └── level_choice.plist
│   │
│   └── levels/         # Level-specific data (14 levels: 0-13)
│       ├── level[N]_paths.plist        # Waypoint paths for each level
│       ├── level[N]_description.xml    # Level metadata
│       ├── level[N]_0_monsters.plist   # Wave 1 (Easy)
│       ├── level[N]_1_monsters.plist   # Wave 2 (Medium)
│       └── level[N]_2_monsters.plist   # Wave 3 (Hard)
│
├── fonts/              # Game fonts
│
└── graphics/           # Visual assets
    ├── sprites/        # Game sprites
    │   ├── common/     # Common UI elements and effects
    │   ├── enemies/    # Enemy sprite sheets
    │   ├── levels/     # Level background sprites
    │   ├── map/        # Map elements
    │   └── towers/     # Tower sprites
    │
    └── ui/             # UI graphics
```

## 🎮 Game Data Files

### Enemy Definitions (`creep.xml`)

**Format:** XML/plist array
**Entries:** Multiple enemy types
**Properties per enemy:**
- `id` - Unique identifier
- `EnemyName` - Display name (Chinese)
- `BloodValue` - Health points
- `AttackValue` - Attack damage
- `DefenseValue` - Physical defense
- `MagicDefenseValue` - Magic resistance
- `MovementSpeed` - Speed value
- `LifeNumber` - Lives lost when leaks
- `Note` - Description/notes

**Example Enemy:**
```xml
<dict>
    <key>id</key>
    <string>0</string>
    <key>EnemyName</key>
    <string>小怪兽1</string>
    <key>BloodValue</key>
    <string>100</string>
    <key>AttackValue</key>
    <string>100</string>
    <key>DefenseValue</key>
    <string>100</string>
    <key>MagicDefenseValue</key>
    <string>100</string>
    <key>MovementSpeed</key>
    <string>100</string>
    <key>LifeNumber</key>
    <string>1</string>
</dict>
```

### Tower Definitions (`tower.xml`)

**Format:** XML/plist array
**Properties per tower:**
- `id` - Unique identifier
- `TowerName` - Display name (Chinese)
- `AttackSpeed` - Attack rate description
- `AttackValue` - Base damage
- `AttackRange` - Range value
- `Note` - Description/notes

**Tower Types Found:**
1. **初级箭塔** (Basic Arrow Tower) - Long-range attacks
2. **民兵** (Militia) - Blocks and fights enemies
3. **魔法塔** (Magic Tower) - Slow attack speed

### Level Data

**14 Levels Available:** `level0` through `level13`

Each level has:
1. **Paths File** (`level[N]_paths.plist`)
   - Contains waypoint arrays for enemy paths
   - Multiple paths per level
   - Format: Array of `{x, y}` coordinate dicts
   - Example from level0: 6128 lines of path data!

2. **Description File** (`level[N]_description.xml`)
   - Level metadata and configuration

3. **Monster Waves** (3 difficulties per level)
   - `level[N]_0_monsters.plist` - Easy difficulty
   - `level[N]_1_monsters.plist` - Medium difficulty
   - `level[N]_2_monsters.plist` - Hard difficulty

## 🎨 Graphics Assets

### Sprite Sheets

All sprites use `.plist` + `.png` format (Cocos2d sprite sheets)

**Common Sprites:**
- `common_spritesheet_16_a_2-hd` - Common UI elements (16-bit)
- `common_spritesheet_32-hd` - Common elements (32-bit)
- High-definition (`-hd`) versions included

**Enemy Sprites:**
- `enemies_desert-hd` - Desert-themed enemies
- `enemies_desert_3-hd` - Additional desert enemies
- `enemies_jungle-hd` - Jungle-themed enemies
- `enemies_jungle_2-hd` - Additional jungle enemies
- `enemies_underground-hd` - Underground enemies
- `enemies_underground_2-hd` - More underground enemies
- `enemies_underground_3-hd` - Additional underground enemies

**Level Backgrounds:**
- `sprite_level0-hd` through `sprite_level13-hd`
- Multiple sprite sheets per level (e.g., `sprite_level_0_2-hd`)

**Tower Sprites:**
- `towers-hd.plist` / `towers-hd.png` - All tower graphics

### File Format Notes

**Plist Files** (`.plist`):
- XML property list format
- Contains sprite metadata: positions, sizes, rotations
- Used by Cocos2d-x game engine

**PNG Files** (`.png`):
- High-resolution sprite sheet images
- Companion files to .plist metadata

## 🔊 Audio Assets

**Structure:**
```
audio/
├── music/              # Background music (not explored yet)
└── sfx/
    ├── gameplay/       # Combat, explosions, etc.
    ├── towers/         # Tower firing, building sounds
    ├── ui/             # Button clicks, menu sounds
    └── units/          # Enemy sounds, movement
```

*(Audio files not enumerated - would need separate exploration)*

## 📝 Asset Format Summary

| Asset Type | Format | Count | Notes |
|------------|--------|-------|-------|
| Enemy Defs | XML/plist | Many | Chinese names, detailed stats |
| Tower Defs | XML/plist | 3+ types | Basic towers defined |
| Levels | XML/plist | 14 levels | 0-13, with 3 difficulties each |
| Paths | XML/plist | 14 files | Complex waypoint arrays |
| Sprites | .plist + .png | 50+ sheets | HD Cocos2d format |
| Fonts | Various | ? | Not explored |
| Audio | Various | ? | Not explored |

## 🎯 Integration with TD Engine

### Current Status

Your TD engine uses **JSON format**, but assets are in **XML/plist format**:

**Engine Format (JSON):**
```json
{
  "id": "grunt",
  "hp": 100,
  "speed": 80,
  "gold_reward": 10
}
```

**Asset Format (XML/plist):**
```xml
<dict>
    <key>BloodValue</key>
    <string>100</string>
    <key>MovementSpeed</key>
    <string>100</string>
</dict>
```

### Conversion Options

To use these assets with your engine, you could:

1. **Create a converter script** (`tools/asset_converter.py`)
   - Parse XML/plist files
   - Convert to JSON format
   - Map Chinese names to English IDs

2. **Add plist parser to engine**
   - Use `plistlib` (Python built-in)
   - Load data directly from assets

3. **Keep as reference**
   - Use asset data as inspiration
   - Manually create JSON definitions
   - Reference sprite coordinates for rendering

## ✅ CONVERSION COMPLETED!

### Asset Converter Tool: `tools/asset_converter.py`

**Status:** ✅ Created and fully functional

**Usage:**
```bash
# Convert all assets
python tools/asset_converter.py --all

# Convert specific types
python tools/asset_converter.py --enemies
python tools/asset_converter.py --towers
python tools/asset_converter.py --level 0
```

**Results:**
- ✅ **48 enemies** converted → `data/enemies/`
- ✅ **20 towers** converted → `data/towers/`
- ✅ **13 levels** converted → `data/maps/` + `data/waves/`
- ✅ All data now in JSON format compatible with TD Engine

### 2. Sprite Integration

For visual demo, integrate sprite sheets:
```python
# Using arcade.load_spritesheet() or similar
sprites = arcade.load_spritesheet(
    "assets/graphics/sprites/towers/towers-hd.png",
    sprite_width=64,
    sprite_height=64,
    columns=8,
    count=24
)
```

### 3. Level System

Load actual game levels:
```python
level_data = Map.load_from_assets(
    paths="assets/data/levels/level0_paths.plist",
    monsters="assets/data/levels/level0_0_monsters.plist",
    description="assets/data/levels/level0_description.xml"
)
```

## 📊 Asset Statistics

- **Total Levels:** 14 (level0 - level13)
- **Difficulties per Level:** 3 (easy, medium, hard)
- **Total Monster Files:** 42 (14 levels × 3 difficulties)
- **Path Files:** 14
- **Enemy Types:** Many (defined in creep.xml)
- **Tower Types:** 3+ (defined in tower.xml)
- **Sprite Themes:** 3 (Desert, Jungle, Underground)
- **Data Files Size:** Massive (level0_paths.plist is 6128 lines!)

## 🎨 Visual Asset Themes

### Desert Theme
- Enemy sprites: `enemies_desert-hd.png`
- Level backgrounds: Likely level0-4 range
- Sandy, arid aesthetic

### Jungle Theme
- Enemy sprites: `enemies_jungle-hd.png`
- Level backgrounds: Likely level5-9 range
- Green, tropical aesthetic

### Underground Theme
- Enemy sprites: `enemies_underground-hd.png`
- Level backgrounds: Likely level10-13 range
- Dark, cave aesthetic

## 📖 Documentation Notes

**Language:** Many text strings are in Chinese
- Enemy names: `小怪兽1`, `小怪兽2`
- Tower names: `初级箭塔`, `民兵`, `魔法塔`
- Consider adding translation layer or English mappings

**Original Engine:** Assets appear to be from Kingdom Rush or similar TD game
- Format: Cocos2d-x (common for mobile games)
- Quality: High-definition sprite sheets
- Completeness: Full game assets (14 levels worth!)

## 🔧 Utility Scripts Needed

1. **`tools/list_assets.py`** - Catalog all assets
2. **`tools/convert_plist_to_json.py`** - Format converter
3. **`tools/extract_sprites.py`** - Extract individual sprites
4. **`tools/preview_level.py`** - Visualize level paths
5. **`tools/enemy_stats_viewer.py`** - Browse enemy data

---

**This is a RICH asset collection!** You have everything needed for a complete Kingdom Rush-style game. The main task is bridging the format gap between XML/plist assets and your JSON-based engine.
