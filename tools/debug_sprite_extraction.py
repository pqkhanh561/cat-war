"""Debug sprite extraction to see what's actually being loaded."""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from td_engine.sprite_loader import SpriteAtlas

# Load atlas
plist_path = Path("assets/graphics/sprites/enemies/enemies_desert-hd.plist")
atlas = SpriteAtlas(plist_path)

# Check desertThug_0001
frame_name = "desertThug_0001.png"
sprite_info = atlas.sprites[frame_name]

print(f"Frame: {frame_name}")
print(f"  textureRect: ({sprite_info.x}, {sprite_info.y}, {sprite_info.width}, {sprite_info.height})")
print(f"  Atlas texture size: {atlas.texture.width} x {atlas.texture.height}")
print(f"  Y-flipped for Arcade: {atlas.texture.height - sprite_info.y - sprite_info.height}")
print()

# Extract texture
texture = atlas.get_sprite(frame_name)
if texture:
    print(f"Extracted texture size: {texture.width} x {texture.height}")
    print(f"Expected size: {sprite_info.width} x {sprite_info.height}")
else:
    print("Failed to extract texture")
