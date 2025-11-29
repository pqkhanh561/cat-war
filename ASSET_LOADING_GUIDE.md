# Asset Loading Guide - Correct Flow for Sprite Offsets

## Problem Identified

The sprites are being loaded but **incorrectly positioned** due to misunderstanding of how `spriteOffset` works in Cocos2d plist files.

## Understanding Cocos2d Plist Format

### Key Fields in Plist

Based on the [Game Development Stack Exchange](https://gamedev.stackexchange.com/questions/18758/in-cocos2ds-plist-output-what-are-offset-colorsourcerect-and-these-other) explanation:

1. **`textureRect`** - `{{x, y}, {width, height}}`
   - Location of the sprite within the atlas PNG file
   - This is where to extract the sprite image from the packed texture

2. **`spriteSize`** - `{width, height}`
   - The size of the **trimmed** sprite (after removing transparent pixels)
   - Same as the width/height in `textureRect`

3. **`spriteSourceSize`** - `{width, height}`
   - The **original canvas size** before trimming
   - This is the logical size the sprite should occupy

4. **`spriteOffset`** - `{x, y}`
   - **CRITICAL**: Offset is relative to the **center** of the sprite
   - Represents the offset from the center of the original canvas to the center of the trimmed sprite
   - Formula: `offset = center_of_trimmed - center_of_original`

5. **`spriteColorRect`** - `{{x, y}, {width, height}}`
   - Position of the trimmed content within the original canvas
   - Shows where the non-transparent pixels were in the original image

6. **`spriteTrimmed`** - `true/false`
   - Whether transparent pixels were removed

### Example Analysis

For `desertThug_0001.png`:
```
spriteColorRect: {{22, 5}, {20, 32}}
spriteOffset: {0, 1}
spriteSize: {20, 32}
spriteSourceSize: {64, 44}
textureRect: {{362, 708}, {20, 32}}
```

**What this means:**
- Original canvas: 64×44 pixels
- Trimmed sprite: 20×32 pixels (saved 44 pixels!)
- In the original canvas, the content was at position (22, 5)
- The sprite offset is {0, 1} from the center

**Calculation:**
- Original center: (64/2, 44/2) = (32, 22)
- Trimmed content center in original coords: (22 + 20/2, 5 + 32/2) = (32, 21)
- Offset: (32 - 32, 21 - 22) = (0, -1) ... but plist shows {0, 1}

**Note**: The Y-axis is inverted in Cocos2d (top-left origin), so the offset sign is flipped.

## Current Implementation Issues

### What's Wrong

In [sprite_loader.py:186-191](src/td_engine/sprite_loader.py#L186-L191):

```python
# Current code
texture_with_offset = TextureWithOffset(
    texture,
    float(sprite_info.offset_x),  # ❌ WRONG: Using offset directly
    float(sprite_info.offset_y)
)
```

In [kingdom_rush_visual.py:332-333](src/td_engine/demo/kingdom_rush_visual.py#L332-L333):

```python
# Current positioning
offset_x = frame_with_offset.offset_x * sprite.scale_x
offset_y = frame_with_offset.offset_y * sprite.scale_y
sprite.center_x = enemy.pos.x + offset_x  # ❌ WRONG: Adding offset
sprite.center_y = enemy.pos.y + offset_y
```

### Why It's Wrong

The `spriteOffset` in the plist is **relative to the center**, not an absolute positioning offset. When you trim a sprite:

1. The trimmed sprite is smaller than the original canvas
2. The offset tells you how far the trimmed sprite's center has moved from the original center
3. When rendering, you need to **compensate** for this by adjusting the anchor point or rendering position

## Correct Implementation

### Understanding Arcade's Coordinate System

Arcade uses **bottom-left origin** while Cocos2d uses **top-left origin**. However, for sprite offsets (which are center-relative), the Y-inversion is already handled in our texture extraction.

### Option 1: Adjust Anchor Point (Recommended)

The proper Cocos2d way is to adjust the sprite's anchor point based on where the trimmed content sits within the original canvas:

```python
# Calculate anchor point adjustment
# spriteColorRect tells us where content is in original canvas
content_center_x = sprite_info.spriteColorRect.x + sprite_info.width / 2
content_center_y = sprite_info.spriteColorRect.y + sprite_info.height / 2

# Original canvas center
original_center_x = sprite_info.source_width / 2
original_center_y = sprite_info.source_height / 2

# Anchor point offset (normalized to sprite size)
anchor_offset_x = (original_center_x - content_center_x) / sprite_info.width
anchor_offset_y = (original_center_y - content_center_y) / sprite_info.height

# In Arcade, default anchor is (0.5, 0.5) at center
# Adjust sprite position by this offset
sprite.center_x = world_pos_x
sprite.center_y = world_pos_y
# No offset needed - sprite already at correct position!
```

**However**, Arcade doesn't support custom anchor points easily, so we use:

### Option 2: Position Adjustment (Arcade-friendly)

Since we can't change anchor points in Arcade easily, we adjust the sprite position:

```python
# The spriteOffset is center-to-center offset
# When sprite is trimmed, its center moves
# We need to compensate by moving sprite back

# For bottom-left origin (Arcade):
sprite.center_x = enemy.pos.x - offset_x
sprite.center_y = enemy.pos.y - offset_y  # Note: might need Y-flip
```

### Option 3: Use spriteColorRect (Most Accurate)

The most accurate method calculates the offset from `spriteColorRect`:

```python
# spriteColorRect: {{x, y}, {w, h}} in original canvas
# spriteSourceSize: {original_w, original_h}

# Calculate where trimmed sprite should be positioned
# relative to the original sprite's center

# Center of original canvas (where we want to position the entity)
original_center_x = sprite_info.source_width / 2
original_center_y = sprite_info.source_height / 2

# Parse spriteColorRect
color_rect = sprite_info.spriteColorRect  # {{22, 5}, {20, 32}}
trimmed_left = color_rect[0][0]  # 22
trimmed_top = color_rect[0][1]   # 5
trimmed_width = color_rect[1][0]  # 20
trimmed_height = color_rect[1][1] # 32

# Center of trimmed content in original canvas
content_center_x = trimmed_left + trimmed_width / 2
content_center_y = trimmed_top + trimmed_height / 2

# Offset from original center to trimmed center
offset_x = content_center_x - original_center_x
offset_y = content_center_y - original_center_y

# Apply to sprite position (Arcade uses bottom-left, Cocos uses top-left)
# Need to flip Y because Cocos2d Y-axis points down, Arcade points up
sprite.center_x = enemy.pos.x + offset_x
sprite.center_y = enemy.pos.y - offset_y  # Flip Y
```

## Correct Flow Diagram

```
┌─────────────────────────────────────────────────────────┐
│ 1. LOAD PLIST FILE                                      │
│    - Parse XML/binary plist                             │
│    - Extract frames dictionary                          │
└─────────────────────┬───────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────┐
│ 2. PARSE SPRITE FRAME DATA                              │
│    - textureRect: {{x, y}, {w, h}} in atlas             │
│    - spriteSize: {w, h} of trimmed sprite               │
│    - spriteSourceSize: {w, h} of original canvas        │
│    - spriteColorRect: {{x, y}, {w, h}} in original      │
│    - spriteOffset: {x, y} center-to-center offset       │
└─────────────────────┬───────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────┐
│ 3. EXTRACT TEXTURE FROM ATLAS                           │
│    - Load atlas PNG                                     │
│    - Crop using textureRect coordinates                 │
│    - Handle Y-axis flip (Cocos2d vs Arcade)             │
│    - Store extracted texture                            │
└─────────────────────┬───────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────┐
│ 4. CALCULATE POSITIONING OFFSET                         │
│                                                          │
│  Method A: Use spriteOffset directly                    │
│    offset_x = spriteOffset.x                            │
│    offset_y = -spriteOffset.y  (flip Y)                 │
│                                                          │
│  Method B: Calculate from spriteColorRect (RECOMMENDED) │
│    content_center = colorRect.pos + colorRect.size/2    │
│    original_center = sourceSize / 2                     │
│    offset = content_center - original_center            │
│    offset_y = -offset_y  (flip Y for Arcade)            │
└─────────────────────┬───────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────┐
│ 5. STORE TEXTURE WITH OFFSET                            │
│    TextureWithOffset(texture, offset_x, offset_y)       │
└─────────────────────┬───────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────┐
│ 6. RENDER SPRITE                                        │
│    sprite.center_x = entity.world_x + offset_x * scale  │
│    sprite.center_y = entity.world_y + offset_y * scale  │
│    sprite.texture = frames[current_frame].texture       │
└─────────────────────────────────────────────────────────┘
```

## Recommended Fix

### Update SpriteInfo Class

Add parsing of `spriteColorRect`:

```python
# In sprite_loader.py, SpriteInfo.__init__()

# Parse sprite color rect (trimmed content position in original canvas)
sprite_color_rect = data.get("spriteColorRect", "{{0, 0}, {0, 0}}")
sprite_color_rect = sprite_color_rect.replace("{", "").replace("}", "")
rect_parts = [float(x.strip()) for x in sprite_color_rect.split(",")]
self.color_rect_x = int(rect_parts[0])
self.color_rect_y = int(rect_parts[1])
self.color_rect_width = int(rect_parts[2])
self.color_rect_height = int(rect_parts[3])
```

### Update get_animation_frames()

Calculate correct offset:

```python
# In get_animation_frames()
if frame_name in self.sprites:
    texture = self.get_sprite(frame_name)
    if texture:
        sprite_info = self.sprites[frame_name]

        # Calculate offset from spriteColorRect
        if sprite_info.trimmed:
            # Center of original canvas
            original_center_x = sprite_info.source_width / 2.0
            original_center_y = sprite_info.source_height / 2.0

            # Center of trimmed content in original canvas
            content_center_x = sprite_info.color_rect_x + sprite_info.color_rect_width / 2.0
            content_center_y = sprite_info.color_rect_y + sprite_info.color_rect_height / 2.0

            # Offset (Cocos2d uses top-left origin, Y points down)
            offset_x = content_center_x - original_center_x
            offset_y = content_center_y - original_center_y

            # Flip Y for Arcade (bottom-left origin, Y points up)
            offset_y = -offset_y
        else:
            # No trimming, no offset
            offset_x = 0.0
            offset_y = 0.0

        texture_with_offset = TextureWithOffset(texture, offset_x, offset_y)
        frames.append(texture_with_offset)
```

### Update Rendering

In `kingdom_rush_visual.py` and `show_level_sprites.py`:

```python
# Apply offset correctly
if hasattr(sprite, 'frames_with_offset') and len(sprite.frames_with_offset) > 0:
    frame_index = int(enemy.animation_frame) % len(sprite.frames_with_offset)
    frame_with_offset = sprite.frames_with_offset[frame_index]

    # Offset is already calculated correctly, just apply with scale
    offset_x = frame_with_offset.offset_x * sprite.scale
    offset_y = frame_with_offset.offset_y * sprite.scale

    sprite.center_x = enemy.pos.x + offset_x
    sprite.center_y = enemy.pos.y + offset_y
```

## Testing the Fix

### Visual Verification

1. Run the sprite viewer:
   ```bash
   python tools/show_level_sprites.py --level 0 --visual
   ```

2. Check that sprites are centered correctly:
   - Sprite should not "jump" between animation frames
   - Feet should stay at consistent Y position during walk cycle
   - Center of mass should remain stable

### Debug Output

Add debug logging to verify offsets:

```python
print(f"Frame: {frame_name}")
print(f"  Original size: {sprite_info.source_width}×{sprite_info.source_height}")
print(f"  Trimmed size: {sprite_info.width}×{sprite_info.height}")
print(f"  Color rect: ({sprite_info.color_rect_x}, {sprite_info.color_rect_y})")
print(f"  Calculated offset: ({offset_x:.2f}, {offset_y:.2f})")
print(f"  Plist offset: ({sprite_info.offset_x}, {sprite_info.offset_y})")
```

## References

- [Stack Overflow - TexturePacker pList Schema](https://stackoverflow.com/questions/14554846/what-are-offset-and-sourcecolorrect-keys-texturepacker-plist-schema)
- [Game Development Stack Exchange - Cocos2d plist fields](https://gamedev.stackexchange.com/questions/18758/in-cocos2ds-plist-output-what-are-offset-colorsourcerect-and-these-other)
- [Cocos2d-x Documentation - SpriteFrame](https://docs.cocos2d-x.org/api-ref/cplusplus/V3.17/d3/d35/classcocos2d_1_1_sprite_frame.html)

## Summary

**Root Cause**: The `spriteOffset` field in plist files represents the center-to-center offset between the trimmed sprite and the original canvas, NOT a direct positioning offset.

**Correct Approach**:
1. Parse `spriteColorRect` to determine where trimmed content sits in original canvas
2. Calculate offset from original center to trimmed content center
3. Flip Y-axis for Arcade's coordinate system
4. Apply offset when positioning sprite for rendering

**Expected Result**: Sprites should be positioned correctly with no "jumping" during animation, and the sprite's visual center should align with the entity's world position.
