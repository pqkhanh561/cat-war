"""
Verify sprite offset calculations are correct.

This script loads a few sprite frames and prints out the offset calculations
to verify they match the expected values from the plist file.

Usage:
    python tools/verify_sprite_offsets.py
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from td_engine.sprite_loader import SpriteAtlas


def verify_offsets():
    """Verify sprite offset calculations."""

    print("=" * 70)
    print("SPRITE OFFSET VERIFICATION")
    print("=" * 70)
    print()

    # Load desert atlas
    plist_path = Path("assets/graphics/sprites/enemies/enemies_desert-hd.plist")

    if not plist_path.exists():
        print(f"Error: Plist file not found: {plist_path}")
        return

    print(f"Loading atlas: {plist_path.name}")
    atlas = SpriteAtlas(plist_path)
    print()

    # Test frames
    test_frames = [
        "desertThug_0001.png",
        "desertThug_0010.png",
        "desertArcher_0001.png",
        "desertArcher_0010.png",
    ]

    for frame_name in test_frames:
        if frame_name not in atlas.sprites:
            print(f"Frame not found: {frame_name}")
            continue

        sprite_info = atlas.sprites[frame_name]

        print(f"Frame: {frame_name}")
        print("-" * 70)

        # Original plist values
        print(f"  Original Canvas Size: {sprite_info.source_width} x {sprite_info.source_height}")
        print(f"  Trimmed Sprite Size:  {sprite_info.width} x {sprite_info.height}")
        print(f"  Trimmed: {sprite_info.trimmed}")
        print()

        print(f"  Plist Values:")
        print(f"    spriteColorRect:  {{{{%d, %d}}, {{%d, %d}}}}" % (
            sprite_info.color_rect_x, sprite_info.color_rect_y,
            sprite_info.color_rect_width, sprite_info.color_rect_height
        ))
        print(f"    spriteOffset:     {{{sprite_info.offset_x}, {sprite_info.offset_y}}}")
        print()

        # Calculate offset using our method
        if sprite_info.trimmed:
            # Center of original canvas
            original_center_x = sprite_info.source_width / 2.0
            original_center_y = sprite_info.source_height / 2.0

            # Center of trimmed content in original canvas
            content_center_x = sprite_info.color_rect_x + sprite_info.color_rect_width / 2.0
            content_center_y = sprite_info.color_rect_y + sprite_info.color_rect_height / 2.0

            # Offset (Cocos2d coordinates)
            cocos_offset_x = content_center_x - original_center_x
            cocos_offset_y = content_center_y - original_center_y

            # For Arcade (flip Y)
            arcade_offset_x = cocos_offset_x
            arcade_offset_y = -cocos_offset_y

            print(f"  Calculated Offsets:")
            print(f"    Original Center:  ({original_center_x:.1f}, {original_center_y:.1f})")
            print(f"    Content Center:   ({content_center_x:.1f}, {content_center_y:.1f})")
            print(f"    Cocos2d Offset:   ({cocos_offset_x:.1f}, {cocos_offset_y:.1f})")
            print(f"    Arcade Offset:    ({arcade_offset_x:.1f}, {arcade_offset_y:.1f})")
            print()

            # Verify against plist offset
            diff_x = abs(cocos_offset_x - sprite_info.offset_x)
            diff_y = abs(cocos_offset_y - sprite_info.offset_y)

            if diff_x <= 1.0 and diff_y <= 1.0:
                print(f"  OK: Offset calculation matches plist (within 1px tolerance)")
            else:
                print(f"  WARNING: Offset differs from plist:")
                print(f"      Expected: ({sprite_info.offset_x}, {sprite_info.offset_y})")
                print(f"      Got:      ({cocos_offset_x:.1f}, {cocos_offset_y:.1f})")
                print(f"      Diff:     ({diff_x:.1f}, {diff_y:.1f})")
        else:
            print(f"  INFO: No trimming, offset should be (0, 0)")

        print()

    print("=" * 70)
    print("VERIFICATION COMPLETE")
    print("=" * 70)


if __name__ == "__main__":
    verify_offsets()
