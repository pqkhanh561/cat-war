"""
Asset Converter - Convert XML/plist game assets to JSON format

This tool converts the original game assets (XML/plist format) to the JSON format
used by the TD engine.

Usage:
    python tools/asset_converter.py --all
    python tools/asset_converter.py --enemies
    python tools/asset_converter.py --towers
    python tools/asset_converter.py --level 0
"""

import argparse
import json
import plistlib
from pathlib import Path
from typing import Any


# Chinese to English mappings for enemy types
ENEMY_NAME_MAP = {
    "小怪兽1": "grunt",
    "小怪兽2": "runner",
    "小怪兽3": "zombie_spawner",
    "小怪兽4": "scout",
    "小怪兽5": "soldier",
    "小怪兽6": "warrior",
    "小怪兽7": "berserker",
    "小怪兽8": "shaman",
    "小怪兽9": "wolf_rider",
    "小怪兽10": "giant",
}

# Chinese to English mappings for tower types
TOWER_NAME_MAP = {
    "初级箭塔": "archer_basic",
    "民兵": "barracks_basic",
    "魔法塔": "mage_basic",
    "大炮": "artillery_basic",
    "中级箭塔": "archer_medium",
    "步兵": "barracks_medium",
}

# Attack speed to fire rate conversion
ATTACK_SPEED_MAP = {
    "一般": 1.0,
    "快": 0.7,
    "慢": 1.5,
    "非常慢": 2.0,
    "无": 0.0,  # Barracks don't shoot
}


def parse_plist_file(filepath: Path) -> Any:
    """Parse a plist file (XML format)."""
    with open(filepath, "rb") as f:
        return plistlib.load(f)


def convert_enemies(input_path: Path, output_dir: Path) -> None:
    """Convert creep.xml to individual enemy JSON files."""
    print(f"Converting enemies from {input_path}...")
    
    data = parse_plist_file(input_path)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    enemies_converted = 0
    for enemy_dict in data:
        # Skip entries without required fields
        if "id" not in enemy_dict or "EnemyName" not in enemy_dict:
            continue
            
        enemy_id = int(enemy_dict["id"])
        chinese_name = enemy_dict["EnemyName"]
        
        # Get English name or generate one
        english_name = ENEMY_NAME_MAP.get(chinese_name, f"enemy_{enemy_id}")
        
        # Convert stats
        hp = int(enemy_dict["BloodValue"])
        speed = int(enemy_dict["MovementSpeed"])
        defense = int(enemy_dict["DefenseValue"])
        magic_defense = int(enemy_dict["MagicDefenseValue"])
        lives_lost = int(enemy_dict["LifeNumber"])
        
        # Calculate gold reward based on difficulty (rough heuristic)
        gold_reward = max(5, hp // 20 + lives_lost * 5)
        
        enemy_json = {
            "id": english_name,
            "display_name": chinese_name,
            "hp": hp,
            "speed": speed,
            "defense": defense,
            "magic_defense": magic_defense,
            "lives_lost": lives_lost,
            "gold_reward": gold_reward,
            "note": enemy_dict.get("Note", "")
        }
        
        output_file = output_dir / f"{english_name}.json"
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(enemy_json, f, indent=2, ensure_ascii=False)
        
        enemies_converted += 1
    
    print(f"✓ Converted {enemies_converted} enemies to {output_dir}")


def convert_towers(input_path: Path, output_dir: Path) -> None:
    """Convert tower.xml to individual tower JSON files."""
    print(f"Converting towers from {input_path}...")
    
    data = parse_plist_file(input_path)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    towers_converted = 0
    for tower_dict in data:
        # Skip entries without required fields
        if "id" not in tower_dict or "TowerName" not in tower_dict:
            continue
            
        tower_id = int(tower_dict["id"])
        chinese_name = tower_dict["TowerName"]
        
        # Get English name or generate one
        english_name = TOWER_NAME_MAP.get(chinese_name, f"tower_{tower_id}")
        
        # Convert attack speed
        attack_speed_str = tower_dict["AttackSpeed"]
        if attack_speed_str.isdigit():
            fire_rate = 1.0 / (int(attack_speed_str) / 5.0)  # Convert to rate
        else:
            fire_rate = ATTACK_SPEED_MAP.get(attack_speed_str, 1.0)
        
        # Base stats
        try:
            damage = int(tower_dict["AttackValue"])
        except ValueError:
            damage = 0  # Non-numeric (like "无" for no attack)
        
        try:
            attack_range = int(tower_dict["AttackRange"]) * 10  # Scale up range
        except ValueError:
            attack_range = 50  # Default range
        
        # Estimate cost based on tower level
        cost = 100 + tower_id * 20
        
        tower_json = {
            "id": english_name,
            "display_name": chinese_name,
            "cost": cost,
            "stats": {
                "range": attack_range,
                "damage": damage,
                "fire_rate": fire_rate,
                "projectile_speed": 200
            },
            "upgrades": [],
            "note": tower_dict.get("Note", "")
        }
        
        output_file = output_dir / f"{english_name}.json"
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(tower_json, f, indent=2, ensure_ascii=False)
        
        towers_converted += 1
    
    print(f"✓ Converted {towers_converted} towers to {output_dir}")


def convert_level_paths(input_path: Path, output_file: Path, level_id: int) -> dict:
    """Convert level paths from plist to JSON format."""
    print(f"Converting paths from {input_path}...")
    
    data = parse_plist_file(input_path)
    paths_data = data["paths"]
    
    # Convert paths to lane format
    lanes = {}
    for i, path_group in enumerate(paths_data):
        lane_name = ["center", "left", "right", "top", "bottom"][i % 5]
        
        # Each path_group is an array of paths
        # We'll use the first path in each group
        if path_group:
            first_path = path_group[0]
            waypoints = []
            
            # Sample waypoints (take every 20th point to simplify)
            for j, point_dict in enumerate(first_path):
                if j % 20 == 0 or j == len(first_path) - 1:
                    x = float(point_dict["x"])
                    y = float(point_dict["y"])
                    waypoints.append([round(x, 1), round(y, 1)])
            
            lanes[f"{lane_name}_{i}"] = {"waypoints": waypoints}
    
    return lanes


def convert_level_waves(input_path: Path, output_file: Path, level_id: int) -> list:
    """Convert level monster waves from plist to JSON format."""
    print(f"Converting waves from {input_path}...")
    
    data = parse_plist_file(input_path)
    
    # Get initial game data
    game_data = data["data"][0]
    initial_gold = int(game_data["gold"])
    initial_lives = int(game_data["life"])
    wave_count = int(game_data["wave"])
    
    # Convert monsters
    monsters_data = data["monsters"]
    waves = []
    
    current_time = 0.0
    for wave_idx, wave_group in enumerate(monsters_data):
        for spawn_group in wave_group:
            for spawn in spawn_group:
                enemy_type = int(spawn["type"])
                
                # Skip -1 (delays/empty slots)
                if enemy_type < 0:
                    current_time += 1.0
                    continue
                
                # Map enemy type to English name
                enemy_name = ENEMY_NAME_MAP.get(f"小怪兽{enemy_type + 1}", f"enemy_{enemy_type}")
                
                path_id = int(spawn["path"])
                road_id = int(spawn["road"])
                lane_name = f"center_{path_id}" if path_id < 3 else f"lane_{path_id}"
                
                wave_event = {
                    "t": round(current_time, 1),
                    "spawn": enemy_name,
                    "count": 1,
                    "spacing": 0.5,
                    "lane": lane_name
                }
                waves.append(wave_event)
                
                current_time += 0.5
    
    return waves, initial_gold, initial_lives


def convert_level(level_id: int, assets_dir: Path, output_dir: Path) -> None:
    """Convert a complete level (paths + waves)."""
    print(f"\n=== Converting Level {level_id} ===")
    
    # Convert paths
    paths_file = assets_dir / "data" / "levels" / f"level{level_id}_paths.plist"
    if not paths_file.exists():
        print(f"✗ Paths file not found: {paths_file}")
        return
    
    lanes = convert_level_paths(paths_file, None, level_id)
    
    # Convert waves (difficulty 0 = easy)
    waves_file = assets_dir / "data" / "levels" / f"level{level_id}_0_monsters.plist"
    if not waves_file.exists():
        print(f"✗ Waves file not found: {waves_file}")
        return
    
    waves, initial_gold, initial_lives = convert_level_waves(waves_file, None, level_id)
    
    # Read description
    desc_file = assets_dir / "data" / "levels" / f"level{level_id}_description.xml"
    level_name = f"Level {level_id}"
    if desc_file.exists():
        desc_data = parse_plist_file(desc_file)
        if desc_data:
            level_name = desc_data[0].get("blueStrTop", level_name)
    
    # Create map JSON
    map_json = {
        "name": level_name,
        "level_id": level_id,
        "initial_gold": initial_gold,
        "initial_lives": initial_lives,
        "lanes": lanes,
        "pads": []  # TODO: Extract from level data if available
    }
    
    # Save map
    output_dir.mkdir(parents=True, exist_ok=True)
    map_file = output_dir / "maps" / f"level{level_id}.json"
    map_file.parent.mkdir(parents=True, exist_ok=True)
    with open(map_file, "w", encoding="utf-8") as f:
        json.dump(map_json, f, indent=2, ensure_ascii=False)
    
    print(f"✓ Saved map to {map_file}")
    
    # Save waves
    waves_output = output_dir / "waves" / f"level{level_id}.json"
    waves_output.parent.mkdir(parents=True, exist_ok=True)
    with open(waves_output, "w", encoding="utf-8") as f:
        json.dump(waves, f, indent=2, ensure_ascii=False)
    
    print(f"✓ Saved waves to {waves_output}")
    print(f"✓ Level {level_id} converted successfully!")
    print(f"  - {len(lanes)} lanes")
    print(f"  - {len(waves)} wave events")
    print(f"  - Starting gold: {initial_gold}")
    print(f"  - Starting lives: {initial_lives}")


def main():
    parser = argparse.ArgumentParser(description="Convert game assets from XML/plist to JSON")
    parser.add_argument("--all", action="store_true", help="Convert all assets")
    parser.add_argument("--enemies", action="store_true", help="Convert enemy definitions")
    parser.add_argument("--towers", action="store_true", help="Convert tower definitions")
    parser.add_argument("--level", type=int, help="Convert specific level (0-13)")
    parser.add_argument("--assets-dir", type=Path, default=Path("assets"), 
                       help="Assets directory (default: assets)")
    parser.add_argument("--output-dir", type=Path, default=Path("data_converted"),
                       help="Output directory (default: data_converted)")
    
    args = parser.parse_args()
    
    assets_dir = Path(args.assets_dir)
    output_dir = Path(args.output_dir)
    
    if not assets_dir.exists():
        print(f"✗ Assets directory not found: {assets_dir}")
        return
    
    print("=" * 60)
    print("Asset Converter - XML/plist to JSON")
    print("=" * 60)
    
    if args.all or args.enemies:
        enemies_file = assets_dir / "data" / "game" / "creep.xml"
        if enemies_file.exists():
            convert_enemies(enemies_file, output_dir / "enemies")
        else:
            print(f"✗ Enemy file not found: {enemies_file}")
    
    if args.all or args.towers:
        towers_file = assets_dir / "data" / "game" / "tower.xml"
        if towers_file.exists():
            convert_towers(towers_file, output_dir / "towers")
        else:
            print(f"✗ Tower file not found: {towers_file}")
    
    if args.level is not None:
        convert_level(args.level, assets_dir, output_dir)
    
    if args.all:
        # Convert all levels
        print("\n" + "=" * 60)
        print("Converting all levels...")
        print("=" * 60)
        for level_id in range(14):  # 0-13
            try:
                convert_level(level_id, assets_dir, output_dir)
            except Exception as e:
                print(f"✗ Error converting level {level_id}: {e}")
    
    print("\n" + "=" * 60)
    print("Conversion complete!")
    print(f"Output directory: {output_dir.absolute()}")
    print("=" * 60)


if __name__ == "__main__":
    main()
