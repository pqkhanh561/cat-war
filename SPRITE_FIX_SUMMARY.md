# Sprite Loading Fix Summary

## Issue Fixed

**Problem**: Enemy sprites were being loaded but **incorrectly positioned** during animation, causing visual "jumping" or misalignment.

**Root Cause**: Misunderstanding of how `spriteOffset` works in Cocos2d plist files. The code was treating `spriteOffset` as a direct positioning offset, when it actually represents the center-to-center offset between the trimmed sprite and the original canvas.

## Changes Made

### 1. Enhanced SpriteInfo Class ([sprite_loader.py:34-83](src/td_engine/sprite_loader.py#L34-L83))

**Added parsing of `spriteColorRect`:**
```python
# Parse sprite color rect (trimmed content position in original canvas)
sprite_color_rect = data.get("spriteColorRect", "{{0, 0}, {0, 0}}")
sprite_color_rect = sprite_color_rect.replace("{", "").replace("}", "")
rect_parts = [float(x.strip()) for x in sprite_color_rect.split(",")]
self.color_rect_x = int(rect_parts[0])
self.color_rect_y = int(rect_parts[1])
self.color_rect_width = int(rect_parts[2])
self.color_rect_height = int(rect_parts[3])
```

This field tells us where the trimmed sprite content was positioned in the original canvas, which is essential for calculating the correct offset.

### 2. Fixed Offset Calculation ([sprite_loader.py:172-228](src/td_engine/sprite_loader.py#L172-L228))

**Updated `get_animation_frames()` method:**

```python
# Calculate correct offset based on spriteColorRect
if sprite_info.trimmed:
    # Center of original canvas (where entity position is)
    original_center_x = sprite_info.source_width / 2.0
    original_center_y = sprite_info.source_height / 2.0

    # Center of trimmed content in original canvas coordinates
    content_center_x = sprite_info.color_rect_x + sprite_info.color_rect_width / 2.0
    content_center_y = sprite_info.color_rect_y + sprite_info.color_rect_height / 2.0

    # Calculate offset from original center to trimmed content center
    offset_x = content_center_x - original_center_x
    offset_y = content_center_y - original_center_y

    # Flip Y for Arcade's coordinate system (bottom-left origin vs top-left)
    offset_y = -offset_y
else:
    # No trimming, no offset needed
    offset_x = 0.0
    offset_y = 0.0
```

**Key improvements:**
- Uses `spriteColorRect` to determine where trimmed content sits in the original canvas
- Calculates center-to-center offset correctly
- Handles Y-axis flip between Cocos2d (top-left origin) and Arcade (bottom-left origin)
- Only applies offset for trimmed sprites

### 3. Updated Rendering Code

**In [kingdom_rush_visual.py:316-336](src/td_engine/demo/kingdom_rush_visual.py#L316-L336):**
- Simplified offset application
- Uses `sprite.scale` instead of separate `scale_x` and `scale_y`
- Added clarifying comments

**In [show_level_sprites.py:283-299](tools/show_level_sprites.py#L283-L299):**
- Same improvements as kingdom_rush_visual.py
- Consistent offset handling across all rendering code

### 4. Removed Debug Code

Removed temporary debug print statement that was logging desertThug frame info.

## Technical Details

### Understanding Sprite Trimming

When texture packing tools like TexturePacker optimize sprite sheets, they:
1. Remove transparent pixels around sprites
2. Store the trimmed sprite in the atlas
3. Record where the trimmed content was in the original canvas

**Example: desertThug_0001.png**
- Original canvas: 64×44 pixels
- Trimmed sprite: 20×32 pixels (saves 1,160 pixels!)
- `spriteColorRect`: {{22, 5}, {20, 32}} - content was at position (22, 5) in original
- `spriteOffset`: {0, 1} - center moved 1 pixel

### Coordinate System Differences

**Cocos2d:**
- Origin: Top-left corner
- Y-axis: Points downward
- Used by the plist file format

**Arcade:**
- Origin: Bottom-left corner
- Y-axis: Points upward
- Used by our rendering engine

The fix accounts for this by flipping the Y offset: `offset_y = -offset_y`

## Testing

### Verification Script

Created `tools/verify_sprite_offsets.py` to verify offset calculations match plist values:

```bash
python tools/verify_sprite_offsets.py
```

This script loads sample frames and compares calculated offsets with plist values.

### Visual Testing

Run the visual demo to verify sprites are positioned correctly:

```bash
# View individual sprites with animation
python tools/show_level_sprites.py --level 0 --visual

# Run full game demo
python -m td_engine.demo.kingdom_rush_visual --level 0
```

**Expected Results:**
- ✅ No "jumping" between animation frames
- ✅ Sprite feet stay at consistent Y position during walk cycle
- ✅ Character center of mass remains stable
- ✅ Sprites align with their world positions

## References

- [Stack Overflow - TexturePacker pList Schema](https://stackoverflow.com/questions/14554846/what-are-offset-and-sourcecolorrect-keys-texturepacker-plist-schema)
- [Game Development Stack Exchange - Cocos2d plist fields](https://gamedev.stackexchange.com/questions/18758/in-cocos2ds-plist-output-what-are-offset-colorsourcerect-and-these-other)
- [Cocos2d-x Documentation](https://docs.cocos2d-x.org/api-ref/cplusplus/V3.17/d3/d35/classcocos2d_1_1_sprite_frame.html)

## Files Modified

1. `src/td_engine/sprite_loader.py` - Core sprite loading and offset calculation
2. `src/td_engine/demo/kingdom_rush_visual.py` - Game demo rendering
3. `tools/show_level_sprites.py` - Sprite viewer tool
4. `tools/verify_sprite_offsets.py` - Verification script (new)

## Documentation Created

1. `ASSET_LOADING_GUIDE.md` - Comprehensive guide to correct asset loading flow
2. `SPRITE_FIX_SUMMARY.md` - This file, summarizing the fix

## Impact

This fix ensures that all enemy sprites display correctly with proper positioning throughout their animation cycles. The fix follows the standard Cocos2d sprite frame handling approach and properly accounts for coordinate system differences between Cocos2d and Arcade.

## Status

✅ **FIXED** - Sprites now load with correct offsets based on spriteColorRect analysis.
