"""
Show all sprites that would be loaded for a specific level.

Usage:
    python tools/show_level_sprites.py --level 0
    python tools/show_level_sprites.py --level 1 --verbose
    python tools/show_level_sprites.py --level 0 --visual  (show sprites visually)
"""

import argparse
import json
from pathlib import Path
from collections import Counter
import sys

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    import arcade
    ARCADE_AVAILABLE = True
except ImportError:
    ARCADE_AVAILABLE = False


def load_level_data(level_id: int):
    """Load level data from converted assets."""
    data_dir = Path("data")
    
    # Load map
    map_file = data_dir / "maps" / f"level{level_id}.json"
    with open(map_file, "r", encoding="utf-8") as f:
        map_data = json.load(f)
    
    # Load waves
    waves_file = data_dir / "waves" / f"level{level_id}.json"
    with open(waves_file, "r", encoding="utf-8") as f:
        waves_data = json.load(f)
    
    # Load enemy definitions
    enemies_dir = data_dir / "enemies"
    enemy_defs = {}
    for enemy_file in enemies_dir.glob("*.json"):
        with open(enemy_file, "r", encoding="utf-8") as f:
            enemy_data = json.load(f)
            enemy_defs[enemy_data["id"]] = enemy_data
    
    return map_data, waves_data, enemy_defs


def get_sprite_mapping():
    """Get the enemy type to sprite mapping."""
    return {
        # Desert enemies
        "grunt": ("desert", "desertThug", 1, 22),
        "runner": ("desert", "desertRaider", 1, 22),
        "scout": ("desert", "desertArcher", 1, 22),
        "soldier": ("desert", "desertWolf", 1, 22),
        "warrior": ("desert", "desertMunra", 1, 22),
        "berserker": ("desert", "desertImmortal", 1, 22),
        "shaman": ("desert", "fallen", 1, 22),
        "wolf_rider": ("desert", "desertWolf", 1, 22),
        "giant": ("desert", "tremor", 1, 22),
        "zombie_spawner": ("desert", "scorpion", 1, 22),
    }


def analyze_level_sprites(level_id: int, verbose: bool = False):
    """Analyze and display sprites for a level."""
    
    print(f"\n{'='*60}")
    print(f"SPRITE ANALYSIS FOR LEVEL {level_id}")
    print(f"{'='*60}\n")
    
    # Load level data
    try:
        map_data, waves_data, enemy_defs = load_level_data(level_id)
    except FileNotFoundError as e:
        print(f"❌ Error: {e}")
        return
    
    # Get sprite mapping
    sprite_map = get_sprite_mapping()
    
    # Count enemy types in waves
    enemy_counts = Counter()
    for wave in waves_data:
        enemy_type = wave.get("spawn")
        count = wave.get("count", 1)
        enemy_counts[enemy_type] += count
    
    # Display level info
    print(f"📍 Map: {map_data.get('name', f'Level {level_id}')}")
    print(f"💰 Starting Gold: {map_data.get('initial_gold', 500)}")
    print(f"❤️  Starting Lives: {map_data.get('initial_lives', 20)}")
    print(f"🌊 Total Waves: {len(waves_data)}")
    print(f"👾 Total Enemies: {sum(enemy_counts.values())}")
    print()
    
    # Display sprite atlases needed
    print(f"{'='*60}")
    print("SPRITE ATLASES REQUIRED")
    print(f"{'='*60}\n")
    
    atlases_needed = set()
    for enemy_type in enemy_counts.keys():
        if enemy_type in sprite_map:
            theme, _, _, _ = sprite_map[enemy_type]
            atlases_needed.add(theme)
    
    for theme in sorted(atlases_needed):
        atlas_file = f"assets/graphics/sprites/enemies/enemies_{theme}-hd.plist"
        png_file = f"assets/graphics/sprites/enemies/enemies_{theme}-hd.png"
        
        atlas_exists = Path(atlas_file).exists()
        png_exists = Path(png_file).exists()
        
        status = "[OK]" if (atlas_exists and png_exists) else "[MISSING]"
        print(f"{status} {theme.upper()} theme:")
        print(f"   📄 {atlas_file} {'(exists)' if atlas_exists else '(MISSING)'}")
        print(f"   🖼️  {png_file} {'(exists)' if png_exists else '(MISSING)'}")
        print()
    
    # Display enemy sprites
    print(f"{'='*60}")
    print("ENEMY SPRITES TO BE LOADED")
    print(f"{'='*60}\n")
    
    total_frames = 0
    
    for enemy_type, count in enemy_counts.most_common():
        if enemy_type in sprite_map:
            theme, sprite_prefix, start_frame, end_frame = sprite_map[enemy_type]
            frame_count = end_frame - start_frame + 1
            total_frames += frame_count
            
            # Get enemy stats
            enemy_def = enemy_defs.get(enemy_type, {})
            hp = enemy_def.get("hp", "?")
            speed = enemy_def.get("speed", "?")
            gold = enemy_def.get("gold_reward", "?")
            
            print(f"🎭 {enemy_type.upper()}")
            print(f"   Count: {count} enemies")
            print(f"   Theme: {theme}")
            print(f"   Sprite: {sprite_prefix}")
            print(f"   Frames: {start_frame}-{end_frame} ({frame_count} frames)")
            print(f"   Stats: HP={hp}, Speed={speed}, Gold={gold}")
            
            if verbose:
                print(f"   Frame names: {sprite_prefix}_0001.png ... {sprite_prefix}_{str(end_frame).zfill(4)}.png")
            
            print()
        else:
            print(f"⚠️  {enemy_type.upper()}")
            print(f"   Count: {count} enemies")
            print(f"   Status: NOT MAPPED TO SPRITE (will use fallback circle)")
            print()
    
    # Summary
    print(f"{'='*60}")
    print("SUMMARY")
    print(f"{'='*60}\n")
    print(f"📦 Atlases needed: {len(atlases_needed)}")
    print(f"👾 Unique enemy types: {len(enemy_counts)}")
    print(f"🎬 Total animation frames: {total_frames}")
    print(f"💾 Estimated memory: ~{total_frames * 0.02:.1f} MB (rough estimate)")
    print()


class SpriteViewer(arcade.Window):
    """Visual viewer for level sprites."""
    
    def __init__(self, level_id: int):
        super().__init__(1200, 800, f"Level {level_id} Sprites")
        arcade.set_background_color(arcade.color.DARK_SLATE_GRAY)
        
        self.level_id = level_id
        self.sprites_data = []
        self.current_sprite = 0
        self.animation_frame = 0.0
        self.animation_speed = 10.0  # FPS
        
        # Create sprite lists for rendering
        self.main_sprite_list = arcade.SpriteList()
        self.thumb_sprite_list = arcade.SpriteList()
        
        # Load sprite manager
        from td_engine.sprite_loader import EnemySpriteManager
        sprites_path = Path("assets/graphics/sprites")
        self.sprite_manager = EnemySpriteManager(sprites_path)
        
        # Load level data
        map_data, waves_data, enemy_defs = load_level_data(level_id)
        sprite_map = get_sprite_mapping()
        
        # Get unique enemy types
        enemy_types = set()
        for wave in waves_data:
            enemy_type = wave.get("spawn")
            if enemy_type in sprite_map:
                enemy_types.add(enemy_type)
        
        # Load sprites for each enemy type
        print("\n[DEBUG] Loading sprites for level...")
        for enemy_type in sorted(enemy_types):
            print(f"\n[DEBUG] Processing enemy type: {enemy_type}")
            try:
                # Get sprite mapping info
                if enemy_type in sprite_map:
                    theme, prefix, start, end = sprite_map[enemy_type]
                    print(f"  - Theme: {theme}")
                    print(f"  - Sprite prefix: {prefix}")
                    print(f"  - Frame range: {start}-{end}")
                
                sprite = self.sprite_manager.create_animated_sprite(enemy_type)
                if sprite:
                    print(f"  ✓ Sprite created successfully")
                    print(f"    - Texture count: {len(sprite.textures)}")
                    print(f"    - Scale: ({sprite.scale_x}, {sprite.scale_y})")
                    print(f"    - Has frames_with_offset: {hasattr(sprite, 'frames_with_offset')}")
                    
                    if hasattr(sprite, 'frames_with_offset'):
                        print(f"    - Frames with offset count: {len(sprite.frames_with_offset)}")
                        if len(sprite.frames_with_offset) > 0:
                            first_frame = sprite.frames_with_offset[0]
                            print(f"    - First frame offset: ({first_frame.offset_x}, {first_frame.offset_y})")
                            print(f"    - First frame size: {first_frame.texture.width}×{first_frame.texture.height}")
                    
                    enemy_def = enemy_defs.get(enemy_type, {})
                    self.sprites_data.append({
                        'type': enemy_type,
                        'sprite': sprite,
                        'hp': enemy_def.get('hp', '?'),
                        'speed': enemy_def.get('speed', '?'),
                        'gold': enemy_def.get('gold_reward', '?'),
                        'frame_count': len(sprite.textures)
                    })
                else:
                    print(f"  ✗ Sprite creation returned None")
            except Exception as e:
                print(f"  ✗ Error: {e}")
                import traceback
                traceback.print_exc()
        
        print(f"\n[OK] Loaded {len(self.sprites_data)} sprite types for visual display")
        print("Controls:")
        print("  LEFT/RIGHT : Switch between enemy types")
        print("  UP/DOWN : Adjust animation speed")
        print("  SPACE: Pause/Resume animation")
        print("  ESC: Exit")
        
        # Print initial sprite debug info
        if self.sprites_data:
            self._print_sprite_debug()
    
    def on_draw(self):
        """Render the screen."""
        self.clear()
        
        if not self.sprites_data:
            arcade.draw_text(
                "No sprites loaded",
                self.width // 2, self.height // 2,
                arcade.color.WHITE, 24,
                anchor_x="center"
            )
            return
        
        current = self.sprites_data[self.current_sprite]
        sprite = current['sprite']
        
        # Update sprite position and animation
        center_x = self.width // 2
        center_y = self.height // 2
        sprite.scale = 3.0  # Make it bigger
        
        # Update texture for animation
        if len(sprite.textures) > 0:
            frame_index = int(self.animation_frame) % len(sprite.textures)
            sprite.texture = sprite.textures[frame_index]
        
        # Apply offset for correct positioning (trimmed sprites)
        # The offset is already correctly calculated in sprite_loader.py
        offset_x = 0.0
        offset_y = 0.0
        has_offset = False
        if hasattr(sprite, 'frames_with_offset'):
            frames = sprite.frames_with_offset
            if len(frames) > 0:
                frame_index = int(self.animation_frame) % len(frames)
                frame_with_offset = frames[frame_index]
                # Apply offset with sprite scale (use scale as float, not tuple)
                scale = sprite.scale if isinstance(sprite.scale, (int, float)) else sprite.scale_x
                offset_x = frame_with_offset.offset_x * scale
                offset_y = frame_with_offset.offset_y * scale
                has_offset = True

        sprite.center_x = center_x + offset_x
        sprite.center_y = center_y + offset_y
        
        # Draw sprite using sprite list
        self.main_sprite_list.clear()
        self.main_sprite_list.append(sprite)
        self.main_sprite_list.draw()
        
        # Draw info panel
        y_offset = self.height - 50
        
        arcade.draw_text(
            f"Level {self.level_id} Sprites",
            20, y_offset,
            arcade.color.WHITE, 20, bold=True
        )
        
        y_offset -= 40
        arcade.draw_text(
            f"Enemy Type: {current['type'].upper()}",
            20, y_offset,
            arcade.color.YELLOW, 18, bold=True
        )
        
        y_offset -= 35
        arcade.draw_text(
            f"HP: {current['hp']}  |  Speed: {current['speed']}  |  Gold: {current['gold']}",
            20, y_offset,
            arcade.color.LIGHT_BLUE, 16
        )
        
        y_offset -= 35
        arcade.draw_text(
            f"Frames: {current['frame_count']}  |  Current Frame: {int(self.animation_frame) % current['frame_count'] + 1}",
            20, y_offset,
            arcade.color.LIGHT_GREEN, 16
        )
        
        y_offset -= 35
        arcade.draw_text(
            f"Animation Speed: {self.animation_speed:.1f} FPS",
            20, y_offset,
            arcade.color.LIGHT_GRAY, 16
        )
        
        # Draw debug info about offset
        y_offset -= 35
        if has_offset:
            arcade.draw_text(
                f"Offset Applied: ({offset_x:.2f}, {offset_y:.2f}) px",
                20, y_offset,
                arcade.color.LIGHT_CORAL, 14
            )
        else:
            arcade.draw_text(
                f"Offset: None (no frames_with_offset)",
                20, y_offset,
                arcade.color.GRAY, 14
            )
        
        # Draw debug info about sprite dimensions
        y_offset -= 30
        if sprite.texture:
            arcade.draw_text(
                f"Frame Size: {sprite.texture.width}×{sprite.texture.height} px (scale: {sprite.scale}x)",
                20, y_offset,
                arcade.color.LIGHT_BLUE, 14
            )
        
        # Draw navigation
        arcade.draw_text(
            f"◄ {self.current_sprite + 1} / {len(self.sprites_data)} ►",
            self.width // 2, 50,
            arcade.color.WHITE, 18,
            anchor_x="center", bold=True
        )
        
        # Draw all available sprites as thumbnails at bottom
        thumb_y = 120
        thumb_spacing = 100
        thumb_start_x = (self.width - (len(self.sprites_data) * thumb_spacing)) // 2
        
        # Draw thumbnails
        self.thumb_sprite_list.clear()
        
        for i, sprite_data in enumerate(self.sprites_data):
            thumb_sprite = sprite_data['sprite']
            thumb_x = thumb_start_x + i * thumb_spacing
            
            # Update texture and position
            thumb_sprite.center_x = thumb_x
            thumb_sprite.center_y = thumb_y
            thumb_sprite.scale = 0.8
            
            if len(thumb_sprite.textures) > 0:
                frame_index = int(self.animation_frame) % len(thumb_sprite.textures)
                thumb_sprite.texture = thumb_sprite.textures[frame_index]
            
            self.thumb_sprite_list.append(thumb_sprite)
            
            # Highlight current
            if i == self.current_sprite:
                arcade.draw_rect_outline(
                    arcade.LBWH(thumb_x - 30, thumb_y - 30, 60, 60),
                    arcade.color.YELLOW, 3
                )
            
            # Draw label
            arcade.draw_text(
                sprite_data['type'][:5],
                thumb_x,
                thumb_y - 40,
                arcade.color.WHITE, 10,
                anchor_x="center"
            )
        
        # Draw all thumbnails
        self.thumb_sprite_list.draw()
    
    def on_update(self, delta_time: float):
        """Update animation."""
        self.animation_frame += delta_time * self.animation_speed
    
    def on_key_press(self, key: int, modifiers: int):
        """Handle key press."""
        if key == arcade.key.LEFT:
            self.current_sprite = (self.current_sprite - 1) % len(self.sprites_data)
            self._print_sprite_debug()
        elif key == arcade.key.RIGHT:
            self.current_sprite = (self.current_sprite + 1) % len(self.sprites_data)
            self._print_sprite_debug()
        elif key == arcade.key.UP:
            self.animation_speed = min(30.0, self.animation_speed + 2.0)
        elif key == arcade.key.DOWN:
            self.animation_speed = max(1.0, self.animation_speed - 2.0)
        elif key == arcade.key.SPACE:
            self.animation_speed = 0.0 if self.animation_speed > 0 else 10.0
        elif key == arcade.key.ESCAPE:
            arcade.close_window()
    
    def _print_sprite_debug(self):
        """Print debug info about current sprite."""
        if not self.sprites_data:
            return
        
        current = self.sprites_data[self.current_sprite]
        sprite = current['sprite']
        
        print(f"\n[DEBUG] Switched to sprite: {current['type']}")
        print(f"  - Frame count: {current['frame_count']}")
        print(f"  - Sprite scale: ({sprite.scale_x}, {sprite.scale_y})")
        print(f"  - Current texture: {sprite.texture.width}×{sprite.texture.height} px")
        
        if hasattr(sprite, 'frames_with_offset'):
            print(f"  - Has frames_with_offset: True ({len(sprite.frames_with_offset)} frames)")
            if len(sprite.frames_with_offset) > 0:
                frame = sprite.frames_with_offset[0]
                print(f"  - First frame offset: ({frame.offset_x}, {frame.offset_y})")
        else:
            print(f"  - Has frames_with_offset: False")


def main():
    parser = argparse.ArgumentParser(description="Show sprites loaded for a level")
    parser.add_argument("--level", type=int, default=0, help="Level to analyze (0-12)")
    parser.add_argument("--verbose", "-v", action="store_true", help="Show detailed frame names")
    parser.add_argument("--visual", action="store_true", help="Show sprites visually (requires arcade)")
    
    args = parser.parse_args()
    
    if not (0 <= args.level <= 12):
        print(f"❌ Error: Level must be 0-12, got {args.level}")
        return
    
    if args.visual:
        if not ARCADE_AVAILABLE:
            print("❌ Error: arcade not installed. Install with: pip install arcade")
            return
        
        viewer = SpriteViewer(args.level)
        arcade.run()
    else:
        analyze_level_sprites(args.level, args.verbose)


if __name__ == "__main__":
    main()
