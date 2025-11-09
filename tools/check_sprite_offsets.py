"""Check sprite offset values from plist."""
import plistlib
from pathlib import Path

plist_file = Path("assets/graphics/sprites/enemies/enemies_desert-hd.plist")
with open(plist_file, "rb") as f:
    plist = plistlib.load(f)

frames = plist['frames']

print("DesertThug frame offsets and sizes:")
print("=" * 80)

for i in [1, 3, 5, 10, 15, 20, 22]:
    name = f'desertThug_{i:04d}.png'
    if name in frames:
        f = frames[name]
        print(f"\n{name}:")
        print(f"  textureRect:      {f.get('textureRect')}")
        print(f"  spriteSize:       {f.get('spriteSize')}")
        print(f"  spriteOffset:     {f.get('spriteOffset')}")
        print(f"  spriteSourceSize: {f.get('spriteSourceSize')}")
        print(f"  spriteColorRect:  {f.get('spriteColorRect')}")
        print(f"  spriteTrimmed:    {f.get('spriteTrimmed')}")

print("\n" + "=" * 80)
print("\nKey insight:")
print("  - textureRect: where sprite is in the atlas PNG")
print("  - spriteColorRect: where the visible pixels are in the ORIGINAL canvas")
print("  - spriteSourceSize: original canvas size (64x44 for desertThug)")
print("  - spriteSize: actual trimmed sprite size")
print("  - spriteOffset: how to position trimmed sprite relative to center")
