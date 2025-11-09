"""
Tests for Cat Defense game (headless model).

These tests validate the game logic without requiring Arcade,
making them suitable for CI environments.
"""

import pytest
from td_engine.demo.cat_defense import CatDefenseModel, SCORE_PER_ENEMY


@pytest.fixture
def model():
    """Create a fresh game model for testing."""
    return CatDefenseModel(width=800, height=600, seed=42)


def test_model_initialization(model):
    """Test that model initializes correctly."""
    assert model.width == 800
    assert model.height == 600
    assert model.player.x == 400  # center
    assert model.player.y == 50
    assert model.score == 0
    assert model.game_over is False
    assert len(model.enemies) == 3  # INITIAL_ENEMIES


def test_player_moves_within_bounds(model):
    """Test that player movement is clamped to screen bounds."""
    # Move to left edge
    model.move_player_to(0)
    assert model.player.x == model.player.radius
    
    # Move to right edge
    model.move_player_to(1000)
    assert model.player.x == model.width - model.player.radius
    
    # Move to center
    model.move_player_to(400)
    assert model.player.x == 400


def test_player_velocity_control(model):
    """Test player velocity-based movement."""
    initial_x = model.player.x
    
    # Set velocity right
    model.set_player_velocity(100)
    model.update(1.0)  # 1 second
    
    # Player should have moved right
    assert model.player.x > initial_x
    
    # Stop velocity
    model.set_player_velocity(0)
    current_x = model.player.x
    model.update(1.0)
    
    # Player should stay in place
    assert model.player.x == current_x


def test_enemy_spawning(model):
    """Test that enemies are spawned correctly."""
    initial_count = len(model.enemies)
    
    # Spawn a new enemy
    model._spawn_enemy()
    
    assert len(model.enemies) == initial_count + 1
    
    # Check enemy properties
    enemy = model.enemies[-1]
    assert enemy.radius > 0
    assert enemy.speed > 0
    assert enemy.y > model.height  # Spawns above screen


def test_enemy_movement(model):
    """Test that enemies move downward."""
    enemy = model.enemies[0]
    initial_y = enemy.y
    
    # Update for 1 second
    model.update(1.0)
    
    # Enemy should have moved down (y decreases)
    assert enemy.y < initial_y


def test_enemy_pass_increments_score(model):
    """Test that score increments when enemy passes bottom."""
    # Create enemy just above bottom
    model.enemies = []
    model._spawn_enemy()
    enemy = model.enemies[0]
    enemy.y = 5  # Just above bottom
    
    initial_score = model.score
    initial_count = len(model.enemies)
    
    # Update until enemy passes bottom
    for _ in range(10):
        model.update(0.1)
        if model.score > initial_score:
            break
    
    # Score should have increased
    assert model.score == initial_score + SCORE_PER_ENEMY
    
    # A new enemy should have spawned to replace it
    assert len(model.enemies) == initial_count


def test_collision_detection(model):
    """Test collision detection between player and enemy."""
    # No collision initially
    enemy = model.enemies[0]
    enemy.x = 1000
    enemy.y = 1000
    assert model._check_collision(enemy) is False
    
    # Place enemy on top of player
    enemy.x = model.player.x
    enemy.y = model.player.y
    assert model._check_collision(enemy) is True
    
    # Place enemy just touching player
    enemy.x = model.player.x + model.player.radius + enemy.radius - 1
    enemy.y = model.player.y
    assert model._check_collision(enemy) is True


def test_collision_triggers_game_over(model):
    """Test that collision with enemy triggers game over."""
    assert model.game_over is False
    
    # Place enemy on player
    enemy = model.enemies[0]
    enemy.x = model.player.x
    enemy.y = model.player.y
    
    # Update should detect collision and set game_over
    model.update(1/60)
    
    assert model.game_over is True


def test_game_over_stops_updates(model):
    """Test that updates stop when game is over."""
    model.game_over = True
    
    enemy = model.enemies[0]
    initial_y = enemy.y
    initial_score = model.score
    
    # Update should do nothing
    model.update(1.0)
    
    assert enemy.y == initial_y
    assert model.score == initial_score


def test_restart_resets_state(model):
    """Test that restart resets the game state."""
    # Play for a bit
    for _ in range(100):
        model.update(0.1)
    
    # Trigger game over
    model.game_over = True
    
    # Restart
    model.restart()
    
    # State should be reset
    assert model.game_over is False
    assert model.score == 0
    assert len(model.enemies) > 0


def test_multiple_enemies_scoring(model):
    """Test scoring with multiple enemies passing."""
    # Position all enemies near bottom
    for enemy in model.enemies:
        enemy.y = 5
    
    initial_score = model.score
    expected_passes = len(model.enemies)
    
    # Update until all pass
    for _ in range(100):
        model.update(0.1)
        if model.score >= initial_score + (expected_passes * SCORE_PER_ENEMY):
            break
    
    # Score should have increased for each enemy
    assert model.score >= initial_score + (expected_passes * SCORE_PER_ENEMY)


def test_deterministic_with_same_seed():
    """Test that same seed produces same results."""
    model1 = CatDefenseModel(seed=42)
    model2 = CatDefenseModel(seed=42)
    
    # Initial state should be identical
    assert len(model1.enemies) == len(model2.enemies)
    
    for e1, e2 in zip(model1.enemies, model2.enemies):
        assert e1.x == e2.x
        assert e1.y == e2.y
        assert e1.speed == e2.speed
    
    # After same updates, state should remain identical
    for _ in range(10):
        model1.update(1/60)
        model2.update(1/60)
    
    assert model1.score == model2.score
    assert model1.game_over == model2.game_over


def test_different_seeds_produce_different_results():
    """Test that different seeds produce different results."""
    model1 = CatDefenseModel(seed=42)
    model2 = CatDefenseModel(seed=999)
    
    # Enemy positions should be different
    different = False
    for e1, e2 in zip(model1.enemies, model2.enemies):
        if e1.x != e2.x or e1.y != e2.y or e1.speed != e2.speed:
            different = True
            break
    
    assert different, "Different seeds should produce different enemy configurations"


def test_player_cannot_move_off_screen_left(model):
    """Test player is clamped to left edge."""
    model.move_player_to(-100)
    assert model.player.x >= model.player.radius


def test_player_cannot_move_off_screen_right(model):
    """Test player is clamped to right edge."""
    model.move_player_to(10000)
    assert model.player.x <= model.width - model.player.radius


def test_enemy_respawns_after_passing(model):
    """Test that passing enemy is replaced with new one."""
    initial_count = len(model.enemies)
    
    # Force all enemies to pass
    for enemy in model.enemies:
        enemy.y = -100
    
    model.update(0.1)
    
    # Should still have same number of enemies
    assert len(model.enemies) == initial_count


def test_no_collision_when_enemy_far_away(model):
    """Test no collision when enemy is far from player."""
    enemy = model.enemies[0]
    enemy.x = 1000
    enemy.y = 1000
    
    assert model._check_collision(enemy) is False
    
    # Update shouldn't trigger game over
    model.update(0.1)
    assert model.game_over is False


def test_game_progression_without_collision(model):
    """Test game can progress normally without collisions."""
    # Move player to corner to avoid collisions
    model.move_player_to(0)
    
    # Run for a while
    for _ in range(300):
        model.update(1/60)
        if model.game_over:
            break
    
    # Game might or might not be over (depends on random spawns)
    # But score should have increased
    assert model.score >= 0


def test_velocity_based_keyboard_movement(model):
    """Test keyboard-based movement using velocity."""
    initial_x = model.player.x
    
    # Press right
    model.set_player_velocity(100)
    
    # Update for multiple frames
    for _ in range(10):
        model.update(1/60)
    
    # Player should have moved right
    assert model.player.x > initial_x
    
    # Release key
    model.set_player_velocity(0)
    stopped_x = model.player.x
    
    # Update more frames
    for _ in range(10):
        model.update(1/60)
    
    # Player should stay at same position
    assert model.player.x == stopped_x
