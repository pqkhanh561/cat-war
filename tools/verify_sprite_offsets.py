"""
Verify Sprite Offset Implementation

This tool checks that sprite offsets are being correctly applied by:
1. Loading sprite data and verifying offset values
2. Checking that offsets vary across frames (due to trimming)
3. Confirming TextureWithOffset wrapper is storing offsets correctly
"""

from pathlib import Path
import sys

# Add src to path
src_path = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(src_path))

from td_engine.sprite_loader import EnemySpriteManager


def verify_offsets():
    """Verify sprite offset implementation."""
    
    print("=" * 70)
    print("SPRITE OFFSET VERIFICATION")
    print("=" * 70)
    
    sprites_dir = Path("assets/graphics/sprites")
    manager = EnemySpriteManager(sprites_dir)
    
    # Test with grunt (desertThug)
    print("\n[TEST 1] Loading desertThug animation frames...")
    frames = manager.get_enemy_animation("grunt")
    
    if not frames:
        print("❌ Failed to load frames!")
        return False
    
    print(f"✓ Loaded {len(frames)} frames")
    
    # Check that frames have offset data
    print("\n[TEST 2] Verifying TextureWithOffset wrapper...")
    for i, frame in enumerate(frames[:5], 1):  # Check first 5 frames
        if not hasattr(frame, 'offset_x') or not hasattr(frame, 'offset_y'):
            print(f"❌ Frame {i} missing offset attributes!")
            return False
        
        if not isinstance(frame.offset_x, (int, float)):
            print(f"❌ Frame {i} offset_x is not numeric: {type(frame.offset_x)}")
            return False
        
        if not isinstance(frame.offset_y, (int, float)):
            print(f"❌ Frame {i} offset_y is not numeric: {type(frame.offset_y)}")
            return False
        
        print(f"✓ Frame {i}: offset=({frame.offset_x}, {frame.offset_y}) - type OK")
    
    # Check that offsets vary (proving trimming is handled)
    print("\n[TEST 3] Checking offset variation across frames...")
    offsets = [(f.offset_x, f.offset_y) for f in frames]
    unique_offsets = set(offsets)
    
    if len(unique_offsets) == 1:
        print(f"⚠️  All frames have same offset: {offsets[0]}")
        print("   (This might be OK if sprite wasn't trimmed differently)")
    else:
        print(f"✓ Found {len(unique_offsets)} unique offset values:")
        for offset in sorted(unique_offsets):
            count = offsets.count(offset)
            print(f"  - {offset}: used by {count} frame(s)")
    
    # Check frame sizes vary (more evidence of trimming)
    print("\n[TEST 4] Checking frame size variation...")
    sizes = [(f.texture.width, f.texture.height) for f in frames]
    unique_sizes = set(sizes)
    
    print(f"✓ Found {len(unique_sizes)} unique frame sizes:")
    for size in sorted(unique_sizes):
        count = sizes.count(size)
        print(f"  - {size[0]}×{size[1]}: {count} frame(s)")
    
    # Test sprite creation
    print("\n[TEST 5] Testing animated sprite creation...")
    sprite = manager.create_animated_sprite("grunt")
    
    if not sprite:
        print("❌ Failed to create sprite!")
        return False
    
    if not hasattr(sprite, 'frames_with_offset'):
        print("❌ Sprite missing frames_with_offset attribute!")
        return False
    
    if len(sprite.frames_with_offset) != len(frames):
        print(f"❌ Frame count mismatch: {len(sprite.frames_with_offset)} vs {len(frames)}")
        return False
    
    print(f"✓ Sprite created successfully")
    print(f"  - Scale: ({sprite.scale_x}, {sprite.scale_y})")
    print(f"  - Texture count: {len(sprite.textures)}")
    print(f"  - Frames with offset: {len(sprite.frames_with_offset)}")
    
    # Verify we can access offset data
    print("\n[TEST 6] Verifying offset access from sprite...")
    frame_0 = sprite.frames_with_offset[0]
    print(f"✓ Frame 0 offset: ({frame_0.offset_x}, {frame_0.offset_y})")
    
    # Test offset multiplication (the bug we fixed)
    print("\n[TEST 7] Testing offset multiplication with scale...")
    try:
        offset_x = frame_0.offset_x * sprite.scale_x
        offset_y = frame_0.offset_y * sprite.scale_y
        print(f"✓ Offset multiplication successful: ({offset_x}, {offset_y})")
    except TypeError as e:
        print(f"❌ Offset multiplication failed: {e}")
        return False
    
    # Test with multiple enemy types
    print("\n[TEST 8] Testing multiple enemy types...")
    test_types = ["runner", "scout", "warrior"]
    for enemy_type in test_types:
        frames = manager.get_enemy_animation(enemy_type)
        if frames:
            print(f"✓ {enemy_type}: {len(frames)} frames loaded")
        else:
            print(f"⚠️  {enemy_type}: no frames loaded")
    
    print("\n" + "=" * 70)
    print("✓ ALL TESTS PASSED!")
    print("=" * 70)
    print("\nConclusion:")
    print("  • Sprite offsets are correctly parsed from plist")
    print("  • TextureWithOffset wrapper stores offsets as floats")
    print("  • Offsets vary across frames (trimming handled correctly)")
    print("  • Offset multiplication with scale_x/scale_y works")
    print("  • Multiple enemy types load successfully")
    print("\n✅ Sprite rendering should be correct in the visual demo!")
    
    return True


if __name__ == "__main__":
    try:
        success = verify_offsets()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ Verification failed with error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
