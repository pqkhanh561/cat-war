"""Tests for lives and enemy leak system."""

import pytest

from td_engine.core import Vec2
from td_engine.enemy import Enemy
from td_engine.events import EventBus
from td_engine.path import Path
from td_engine.world import GameModel


def test_game_model_init_with_lives():
    """Test that GameModel initializes with lives."""
    bus = EventBus()
    model = GameModel(bus, lives=20)
    
    assert model.lives == 20
    assert model.max_lives == 20
    assert not model.game_over


def test_game_model_init_default_lives():
    """Test that GameModel has default lives if not specified."""
    bus = EventBus()
    model = GameModel(bus)
    
    assert model.lives == 20
    assert model.max_lives == 20


def test_on_enemy_leaked_decrements_lives():
    """Test that on_enemy_leaked decrements lives."""
    bus = EventBus()
    model = GameModel(bus, lives=10)
    
    # Create a fake enemy
    path = Path([Vec2(0, 0), Vec2(100, 0)])
    enemy = Enemy(pos=Vec2(0, 0), path=path, hp=10, speed=10)
    
    model.on_enemy_leaked(enemy)
    
    assert model.lives == 9


def test_on_enemy_leaked_emits_event():
    """Test that on_enemy_leaked emits enemy.leaked.v1 event."""
    bus = EventBus()
    model = GameModel(bus, lives=10)
    
    events_received = []
    bus.on("enemy.leaked.v1", lambda e: events_received.append(e))
    
    path = Path([Vec2(0, 0), Vec2(100, 0)])
    enemy = Enemy(pos=Vec2(0, 0), path=path, hp=10, speed=10)
    
    model.on_enemy_leaked(enemy)
    
    assert len(events_received) == 1
    event = events_received[0]
    assert event["topic"] == "enemy.leaked.v1"
    assert event["version"] == "1.0.0"
    assert event["data"]["lives_left"] == 9


def test_on_enemy_leaked_game_over_at_zero_lives():
    """Test that game over is triggered at zero lives."""
    bus = EventBus()
    model = GameModel(bus, lives=1)
    
    game_over_events = []
    bus.on("game.over.v1", lambda e: game_over_events.append(e))
    
    path = Path([Vec2(0, 0), Vec2(100, 0)])
    enemy = Enemy(pos=Vec2(0, 0), path=path, hp=10, speed=10)
    
    model.on_enemy_leaked(enemy)
    
    assert model.lives == 0
    assert model.game_over
    assert len(game_over_events) == 1
    
    event = game_over_events[0]
    assert event["topic"] == "game.over.v1"
    assert event["data"]["reason"] == "lives_depleted"


def test_on_enemy_leaked_only_one_game_over():
    """Test that game.over.v1 event is only emitted once."""
    bus = EventBus()
    model = GameModel(bus, lives=2)
    
    game_over_events = []
    bus.on("game.over.v1", lambda e: game_over_events.append(e))
    
    path = Path([Vec2(0, 0), Vec2(100, 0)])
    enemy1 = Enemy(pos=Vec2(0, 0), path=path, hp=10, speed=10)
    enemy2 = Enemy(pos=Vec2(0, 0), path=path, hp=10, speed=10)
    
    model.on_enemy_leaked(enemy1)  # Lives: 1
    model.on_enemy_leaked(enemy2)  # Lives: 0, game over
    
    # Try to leak another (shouldn't emit another game over)
    enemy3 = Enemy(pos=Vec2(0, 0), path=path, hp=10, speed=10)
    model.on_enemy_leaked(enemy3)  # Lives: -1
    
    assert len(game_over_events) == 1


def test_update_detects_leaked_enemies():
    """Test that update() detects and handles enemies that reached the end."""
    bus = EventBus()
    model = GameModel(bus, lives=10)
    
    leaked_events = []
    bus.on("enemy.leaked.v1", lambda e: leaked_events.append(e))
    
    # Create an enemy at the end of its path
    path = Path([Vec2(0, 0), Vec2(100, 0)])
    enemy = Enemy(pos=Vec2(0, 0), path=path, hp=10, speed=10)
    enemy.waypoint = 2  # Past last waypoint index (0 and 1), so reached_end() returns True
    
    model.enemies.append(enemy)
    
    # Update should detect leak
    model.update(0.016)
    
    assert len(leaked_events) == 1
    assert model.lives == 9
    assert len(model.enemies) == 0  # Enemy should be removed


def test_update_removes_leaked_enemies():
    """Test that leaked enemies are removed from the enemy list."""
    bus = EventBus()
    model = GameModel(bus, lives=10)
    
    path = Path([Vec2(0, 0), Vec2(100, 0)])
    enemy1 = Enemy(pos=Vec2(0, 0), path=path, hp=10, speed=10)
    enemy1.waypoint = 2  # At end (past last waypoint)
    
    enemy2 = Enemy(pos=Vec2(0, 0), path=path, hp=10, speed=10)
    enemy2.waypoint = 0  # Not at end
    
    model.enemies.extend([enemy1, enemy2])
    
    model.update(0.016)
    
    assert len(model.enemies) == 1
    assert model.enemies[0] is enemy2


def test_update_stops_when_game_over():
    """Test that update() does nothing when game is over."""
    bus = EventBus()
    model = GameModel(bus, lives=1)
    
    path = Path([Vec2(0, 0), Vec2(100, 0)])
    enemy = Enemy(pos=Vec2(0, 0), path=path, hp=10, speed=10)
    enemy.waypoint = 2  # At end
    
    model.enemies.append(enemy)
    
    # First update triggers game over
    model.update(0.016)
    assert model.game_over
    assert len(model.enemies) == 0
    
    # Add another enemy after game over
    enemy2 = Enemy(pos=Vec2(0, 0), path=path, hp=10, speed=10)
    model.enemies.append(enemy2)
    
    # Update should not process this enemy
    initial_waypoint = enemy2.waypoint
    model.update(0.016)
    assert enemy2.waypoint == initial_waypoint  # Should not have moved


def test_multiple_enemies_leak_in_same_update():
    """Test handling multiple enemies leaking in the same update."""
    bus = EventBus()
    model = GameModel(bus, lives=10)
    
    leaked_events = []
    bus.on("enemy.leaked.v1", lambda e: leaked_events.append(e))
    
    path = Path([Vec2(0, 0), Vec2(100, 0)])
    
    # Create 3 enemies all at the end
    for _ in range(3):
        enemy = Enemy(pos=Vec2(0, 0), path=path, hp=10, speed=10)
        enemy.waypoint = 2  # At end
        model.enemies.append(enemy)
    
    model.update(0.016)
    
    assert len(leaked_events) == 3
    assert model.lives == 7
    assert len(model.enemies) == 0


def test_leak_event_contains_correct_data():
    """Test that leak event contains all required fields."""
    bus = EventBus()
    model = GameModel(bus, lives=5)
    model.seed = 42  # Set seed for determinism
    
    leaked_events = []
    bus.on("enemy.leaked.v1", lambda e: leaked_events.append(e))
    
    path = Path([Vec2(0, 0), Vec2(100, 0)])
    enemy = Enemy(pos=Vec2(0, 0), path=path, hp=10, speed=10)
    enemy.id = "E123"
    enemy.type = "grunt"
    enemy.lane = "center"
    
    model.on_enemy_leaked(enemy)
    
    event = leaked_events[0]
    assert event["topic"] == "enemy.leaked.v1"
    assert event["version"] == "1.0.0"
    assert "timestamp" in event
    assert event["seed"] == 42
    
    data = event["data"]
    assert data["enemy_id"] == "E123"
    assert data["type"] == "grunt"
    assert data["lane"] == "center"
    assert data["lives_left"] == 4


def test_game_over_event_contains_correct_data():
    """Test that game over event contains all required fields."""
    bus = EventBus()
    model = GameModel(bus, lives=1)
    model.seed = 42
    model.score = 1000
    
    game_over_events = []
    bus.on("game.over.v1", lambda e: game_over_events.append(e))
    
    path = Path([Vec2(0, 0), Vec2(100, 0)])
    enemy = Enemy(pos=Vec2(0, 0), path=path, hp=10, speed=10)
    
    model.on_enemy_leaked(enemy)
    
    event = game_over_events[0]
    assert event["topic"] == "game.over.v1"
    assert event["version"] == "1.0.0"
    assert "timestamp" in event
    assert event["seed"] == 42
    
    data = event["data"]
    assert data["reason"] == "lives_depleted"
    assert data["score"] == 1000

