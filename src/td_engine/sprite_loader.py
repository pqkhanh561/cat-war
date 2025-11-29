"""
Sprite Loader - Parse Cocos2d plist files and load sprite atlases

Handles parsing of .plist sprite sheet metadata and loading corresponding
PNG texture atlases for use with Arcade.
"""

import plistlib
from pathlib import Path
from typing import Dict, Tuple, Optional, List
import arcade


class TextureWithOffset:
    """Wrapper for arcade.Texture with offset information."""
    
    def __init__(self, texture: arcade.Texture, offset_x: float, offset_y: float):
        self.texture = texture
        self.offset_x = offset_x
        self.offset_y = offset_y
        
        # Delegate all other attributes to the texture
        self.width = texture.width
        self.height = texture.height
    
    def __getattr__(self, name):
        # Delegate unknown attributes to the wrapped texture
        return getattr(self.texture, name)


class SpriteInfo:
    """Information about a single sprite in an atlas."""
    
    def __init__(self, name: str, data: dict):
        self.name = name

        # Parse texture rectangle: "{{x, y}, {w, h}}" - where sprite is in atlas
        tex_rect = data.get("textureRect", "{{0, 0}, {0, 0}}")
        tex_rect = tex_rect.replace("{", "").replace("}", "")
        parts = [float(x.strip()) for x in tex_rect.split(",")]
        self.x = int(parts[0])
        self.y = int(parts[1])
        self.width = int(parts[2])
        self.height = int(parts[3])

        # Parse sprite size (actual trimmed size)
        sprite_size = data.get("spriteSize", "{0, 0}")
        sprite_size = sprite_size.replace("{", "").replace("}", "")
        size_parts = [float(x.strip()) for x in sprite_size.split(",")]
        self.sprite_width = int(size_parts[0])
        self.sprite_height = int(size_parts[1])

        # Parse sprite offset (center-to-center offset from plist - for reference)
        sprite_offset = data.get("spriteOffset", "{0, 0}")
        sprite_offset = sprite_offset.replace("{", "").replace("}", "")
        offset_parts = [float(x.strip()) for x in sprite_offset.split(",")]
        self.offset_x = float(offset_parts[0])
        self.offset_y = float(offset_parts[1])

        # Parse sprite source size (original canvas size before trimming)
        sprite_source = data.get("spriteSourceSize", "{0, 0}")
        sprite_source = sprite_source.replace("{", "").replace("}", "")
        source_parts = [float(x.strip()) for x in sprite_source.split(",")]
        self.source_width = int(source_parts[0])
        self.source_height = int(source_parts[1])

        # Parse sprite color rect (trimmed content position in original canvas)
        sprite_color_rect = data.get("spriteColorRect", "{{0, 0}, {0, 0}}")
        sprite_color_rect = sprite_color_rect.replace("{", "").replace("}", "")
        rect_parts = [float(x.strip()) for x in sprite_color_rect.split(",")]
        self.color_rect_x = int(rect_parts[0])
        self.color_rect_y = int(rect_parts[1])
        self.color_rect_width = int(rect_parts[2])
        self.color_rect_height = int(rect_parts[3])

        # Rotation flag
        self.rotated = data.get("textureRotated", False)

        # Trimmed flag
        self.trimmed = data.get("spriteTrimmed", False)

        # Aliases (frames that share the same image)
        self.aliases = data.get("aliases", [])


class SpriteAtlas:
    """A sprite atlas loaded from plist + png."""
    
    def __init__(self, plist_path: Path):
        """
        Load a sprite atlas from a plist file.
        
        Args:
            plist_path: Path to the .plist file
        """
        self.plist_path = plist_path
        self.png_path = plist_path.with_suffix(".png")
        
        if not self.png_path.exists():
            raise FileNotFoundError(f"PNG file not found: {self.png_path}")
        
        # Parse plist
        with open(plist_path, "rb") as f:
            plist_data = plistlib.load(f)
        
        # Extract frames
        frames = plist_data.get("frames", {})
        self.sprites: Dict[str, SpriteInfo] = {}
        
        for frame_name, frame_data in frames.items():
            sprite_info = SpriteInfo(frame_name, frame_data)
            self.sprites[frame_name] = sprite_info
            
            # Also add aliases
            for alias in sprite_info.aliases:
                self.sprites[alias] = sprite_info
        
        # Load the texture
        self.texture = arcade.load_texture(str(self.png_path))
        
        print(f"✓ Loaded sprite atlas: {plist_path.name} ({len(self.sprites)} frames)")
    
    def get_sprite(self, frame_name: str) -> Optional[arcade.Texture]:
        """
        Extract a specific sprite from the atlas.
        
        This mimics Cocos2d-x's SpriteFrame behavior:
        - PLIST stores pixel coordinates (x, y, width, height)
        - We extract that rectangle from the loaded texture atlas
        - In C++: GPU uses UV coordinates to render part of texture
        - In Python/Arcade: We create sub-texture objects via crop()
        
        Args:
            frame_name: Name of the frame/sprite (e.g., "desertThug_0001.png")
            
        Returns:
            Arcade texture for the sprite, or None if not found
        """
        if frame_name not in self.sprites:
            return None
        
        info = self.sprites[frame_name]
        
        # Extract sub-texture from atlas
        # Note: Arcade's crop() method uses top-left origin, same as plist!
        # Unlike sprite positioning which uses bottom-left, texture cropping uses top-left
        # So we can use the coordinates directly from the plist
        try:
            if info.rotated:
                # Handle rotated sprites (90 degrees clockwise)
                # For now, just extract without rotation
                # TODO: Add proper rotation support
                pass

            sub_texture = self.texture.crop(
                info.x,
                info.y,  # Use Y coordinate directly - no flip needed for crop()
                info.width,
                info.height
            )
            return sub_texture
        except Exception as e:
            print(f"Warning: Failed to extract sprite {frame_name}: {e}")
            return None
    
    def get_animation_frames(self, prefix: str, start_frame: int = 1, end_frame: int = 22) -> List[TextureWithOffset]:
        """
        Get animation frames for a prefix within a specific range.

        Args:
            prefix: Frame name prefix (e.g., "desertArcher")
            start_frame: Starting frame number (inclusive)
            end_frame: Ending frame number (inclusive)

        Returns:
            List of TextureWithOffset for animation
        """
        frames = []

        # Load frames in the specified range
        for frame_num in range(start_frame, end_frame + 1):
            # Try different padding formats (e.g., _0001, _001, _01, _1)
            for padding in [4, 3, 2, 1]:
                frame_name = f"{prefix}_{str(frame_num).zfill(padding)}.png"
                if frame_name in self.sprites:
                    texture = self.get_sprite(frame_name)
                    if texture:
                        sprite_info = self.sprites[frame_name]

                        # Calculate correct offset based on spriteColorRect
                        # This is the proper way to handle trimmed sprites
                        if sprite_info.trimmed:
                            # Center of original canvas (where entity position is)
                            original_center_x = sprite_info.source_width / 2.0
                            original_center_y = sprite_info.source_height / 2.0

                            # Center of trimmed content in original canvas coordinates
                            # spriteColorRect tells us where the trimmed content was in the original
                            content_center_x = sprite_info.color_rect_x + sprite_info.color_rect_width / 2.0
                            content_center_y = sprite_info.color_rect_y + sprite_info.color_rect_height / 2.0

                            # Calculate offset from original center to trimmed content center
                            # Cocos2d uses top-left origin with Y pointing down
                            offset_x = content_center_x - original_center_x
                            offset_y = content_center_y - original_center_y

                            # Flip Y for Arcade's coordinate system (bottom-left origin, Y points up)
                            offset_y = -offset_y
                        else:
                            # No trimming, no offset needed
                            offset_x = 0.0
                            offset_y = 0.0

                        texture_with_offset = TextureWithOffset(
                            texture,
                            offset_x,
                            offset_y
                        )
                        frames.append(texture_with_offset)
                    break

        return frames


class EnemySpriteManager:
    """Manages enemy sprite atlases and animations."""
    
    def __init__(self, sprites_dir: Path):
        """
        Initialize enemy sprite manager.
        
        Args:
            sprites_dir: Path to sprites directory
        """
        self.sprites_dir = sprites_dir
        self.atlases: Dict[str, SpriteAtlas] = {}
        
        # Enemy type to sprite mapping (theme, prefix)
        self.enemy_sprite_map = {
            # Desert enemies
            "grunt": ("desert", "desertThug"),
            "runner": ("desert", "desertRaider"),
            "scout": ("desert", "desertArcher"),
            "soldier": ("desert", "desertWolf"),
            "warrior": ("desert", "desertMunra"),
            "berserker": ("desert", "desertImmortal"),
            "shaman": ("desert", "fallen"),
            "wolf_rider": ("desert", "desertWolf"),
            
            # More variety
            "giant": ("desert", "tremor"),
            "zombie_spawner": ("desert", "scorpion"),
            
            # Default for unknown
            "enemy_0": ("desert", "desertThug"),
            "enemy_1": ("desert", "desertRaider"),
            "enemy_2": ("desert", "desertArcher"),
            "enemy_3": ("desert", "desertWolf"),
            "enemy_4": ("desert", "desertMunra"),
        }
        
        # Cache for loaded animations
        self.animation_cache: Dict[str, list[arcade.Texture]] = {}
    
    def load_atlas(self, theme: str):
        """
        Load a sprite atlas for a theme.
        
        Args:
            theme: Theme name (desert, jungle, underground)
        """
        if theme in self.atlases:
            return
        
        plist_file = self.sprites_dir / "enemies" / f"enemies_{theme}-hd.plist"
        
        if not plist_file.exists():
            print(f"Warning: Atlas not found: {plist_file}")
            return
        
        try:
            atlas = SpriteAtlas(plist_file)
            self.atlases[theme] = atlas
        except Exception as e:
            print(f"Error loading atlas {theme}: {e}")
    
    def get_enemy_animation(self, enemy_type: str) -> list[arcade.Texture]:
        """
        Get animation frames for an enemy type.
        
        Args:
            enemy_type: Enemy type ID (e.g., "grunt", "runner")
            
        Returns:
            List of textures for animation
        """
        # Check cache
        if enemy_type in self.animation_cache:
            return self.animation_cache[enemy_type]
        
        # Get sprite info
        if enemy_type not in self.enemy_sprite_map:
            # Try with a default
            print(f"Warning: Unknown enemy type '{enemy_type}', using default")
            return []
        
        theme, prefix = self.enemy_sprite_map[enemy_type]
        
        # Load atlas if needed
        self.load_atlas(theme)
        
        if theme not in self.atlases:
            return []
        
        # Get walking animation frames (frames 1-22 based on C++ code)
        atlas = self.atlases[theme]
        frames = atlas.get_animation_frames(prefix, start_frame=1, end_frame=22)
        
        # Cache it
        if frames:
            self.animation_cache[enemy_type] = frames
            print(f"  Loaded {len(frames)} frames for {enemy_type} ({prefix})")
        
        return frames
    
    def create_animated_sprite(self, enemy_type: str) -> Optional[arcade.Sprite]:
        """
        Create an animated sprite for an enemy.
        
        Args:
            enemy_type: Enemy type ID
            
        Returns:
            Arcade sprite with animation, or None if not available
        """
        frames = self.get_enemy_animation(enemy_type)
        
        if not frames:
            return None
        
        # Get sprite info for offset data
        if enemy_type not in self.enemy_sprite_map:
            return None
        
        theme, prefix = self.enemy_sprite_map[enemy_type]
        if theme not in self.atlases:
            return None
        
        atlas = self.atlases[theme]
        
        # Get the first frame's sprite info for offset calculation
        first_frame_name = f"{prefix}_0001.png"
        sprite_info = atlas.sprites.get(first_frame_name)
        
        # Create sprite with first frame
        sprite = arcade.Sprite()
        sprite.textures = [f.texture for f in frames]  # Extract underlying textures
        sprite.texture = frames[0].texture
        sprite.cur_texture_index = 0
        sprite.scale = 0.5  # HD sprites are 2x, scale down
        
        # Store the frames with offset data separately
        sprite.frames_with_offset = frames
        
        return sprite


def main():
    """Test the sprite loader."""
    sprites_dir = Path("assets/graphics/sprites")
    
    print("Testing Sprite Loader...")
    print("=" * 60)
    
    # Test loading desert enemies
    manager = EnemySpriteManager(sprites_dir)
    
    test_enemies = ["grunt", "runner", "scout", "giant"]
    
    for enemy_type in test_enemies:
        print(f"\nTesting {enemy_type}:")
        frames = manager.get_enemy_animation(enemy_type)
        print(f"  Loaded {len(frames)} animation frames")
        
        sprite = manager.create_animated_sprite(enemy_type)
        if sprite:
            print(f"  ✓ Created animated sprite")
        else:
            print(f"  ✗ Failed to create sprite")
    
    print("\n" + "=" * 60)
    print("Test complete!")


if __name__ == "__main__":
    main()
