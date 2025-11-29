"""
Cat Defense - A simple falling enemies game using Python Arcade.

This demo shows how to build a simple game with the TD Engine primitives.
Can run in Arcade mode (with graphics) or headless mode (for CI testing).

Usage:
    python -m td_engine.demo.cat_defense          # Run with Arcade graphics
    python -m td_engine.demo.cat_defense --headless  # Run headless (CLI only)
    python -m td_engine.demo.cat_defense --seed=42   # Set random seed

Controls:
    Arrow Keys: Move player left/right
    Mouse: Move player horizontally
    SPACE: Restart game after game over
"""

import sys
import random
import argparse
from types import SimpleNamespace
from typing import Optional

# Try to import Arcade, but allow headless mode if not available
try:
    import arcade
    ARCADE_AVAILABLE = True
except ImportError:
    ARCADE_AVAILABLE = False
    print("Warning: arcade not installed. Running in headless mode.")

from td_engine.core import Vec2
from td_engine.utils import SeededRng


# Game constants
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
SCREEN_TITLE = "Cat Defense"
PLAYER_RADIUS = 24
PLAYER_SPEED = 400
ENEMY_RADIUS = 18
ENEMY_MIN_SPEED = 80
ENEMY_MAX_SPEED = 200
INITIAL_ENEMIES = 3
SCORE_PER_ENEMY = 10


class CatDefenseModel:
    """
    Headless game model for Cat Defense.
    
    This model can run without Arcade, making it testable in CI.
    The Arcade view wraps this model to provide graphics.
    """
    
    def __init__(self, width: int = SCREEN_WIDTH, height: int = SCREEN_HEIGHT, seed: int = 42):
        """
        Initialize the game model.
        
        Args:
            width: Screen width
            height: Screen height
            seed: Random seed for reproducibility
        """
        self.width = width
        self.height = height
        self.rng = SeededRng(seed)
        
        # Player state
        self.player = SimpleNamespace(
            x=width // 2,
            y=50,
            radius=PLAYER_RADIUS,
            speed=PLAYER_SPEED,
            vx=0  # velocity for keyboard control
        )
        
        # Game state
        self.enemies: list = []
        self.score = 0
        self.game_over = False
        
        # Spawn initial enemies
        for _ in range(INITIAL_ENEMIES):
            self._spawn_enemy()
    
    def _spawn_enemy(self) -> None:
        """Spawn a new enemy at a random position above the screen."""
        x = self.rng.randint(ENEMY_RADIUS, self.width - ENEMY_RADIUS)
        y = self.height + self.rng.randint(0, 200)
        speed = self.rng.uniform(ENEMY_MIN_SPEED, ENEMY_MAX_SPEED)
        
        enemy = SimpleNamespace(
            x=x,
            y=y,
            radius=ENEMY_RADIUS,
            speed=speed
        )
        self.enemies.append(enemy)
    
    def update(self, dt: float) -> None:
        """
        Update game state.
        
        Args:
            dt: Time delta in seconds
        """
        if self.game_over:
            return
        
        # Update player position from velocity (keyboard control)
        if self.player.vx != 0:
            new_x = self.player.x + self.player.vx * dt
            self.move_player_to(new_x)
        
        # Update enemies
        for enemy in list(self.enemies):
            enemy.y -= enemy.speed * dt
            
            # Check if enemy reached bottom
            if enemy.y + enemy.radius <= 0:
                self.score += SCORE_PER_ENEMY
                self.enemies.remove(enemy)
                self._spawn_enemy()
            
            # Check collision with player
            elif self._check_collision(enemy):
                self.game_over = True
    
    def _check_collision(self, enemy) -> bool:
        """
        Check if enemy collides with player using circle-circle collision.
        
        Args:
            enemy: Enemy object to check
            
        Returns:
            True if collision detected
        """
        dx = self.player.x - enemy.x
        dy = self.player.y - enemy.y
        distance_squared = dx * dx + dy * dy
        collision_distance = self.player.radius + enemy.radius
        return distance_squared <= collision_distance * collision_distance
    
    def move_player_to(self, x: float) -> None:
        """
        Move player to x position, clamped to screen bounds.
        
        Args:
            x: Target x position
        """
        min_x = self.player.radius
        max_x = self.width - self.player.radius
        self.player.x = max(min_x, min(max_x, x))
    
    def set_player_velocity(self, vx: float) -> None:
        """
        Set player horizontal velocity for keyboard control.
        
        Args:
            vx: Horizontal velocity
        """
        self.player.vx = vx
    
    def restart(self) -> None:
        """Restart the game with same seed."""
        seed = self.rng.random()  # Get a value to preserve state
        self.__init__(self.width, self.height, seed=int(seed * 1000000))


if ARCADE_AVAILABLE:
    class CatDefense(arcade.Window):
        """
        Cat Defense game using Python Arcade.
        
        A simple game where you dodge falling enemies. Each enemy that
        reaches the bottom gives you points. Collision ends the game.
        """
        
        def __init__(self, seed: int = 42):
            """
            Initialize the game window.
            
            Args:
                seed: Random seed for reproducibility
            """
            super().__init__(SCREEN_WIDTH, SCREEN_HEIGHT, SCREEN_TITLE)
            arcade.set_background_color(arcade.color.AMAZON)
            
            self.model: Optional[CatDefenseModel] = None
            self.seed = seed
            self.setup()
        
        def setup(self) -> None:
            """Set up the game. Call this to restart."""
            self.model = CatDefenseModel(SCREEN_WIDTH, SCREEN_HEIGHT, self.seed)
        
        def on_draw(self) -> None:
            """Render the screen."""
            self.clear()
            
            if self.model is None:
                return
            
            if not self.model.game_over:
                # Draw player (blue circle)
                arcade.draw_circle_filled(
                    self.model.player.x,
                    self.model.player.y,
                    self.model.player.radius,
                    arcade.color.BLUE
                )
                
                # Draw enemies (red circles)
                for enemy in self.model.enemies:
                    arcade.draw_circle_filled(
                        enemy.x,
                        enemy.y,
                        enemy.radius,
                        arcade.color.RED
                    )
                
                # Draw score
                arcade.draw_text(
                    f"Score: {self.model.score}",
                    10, 20,
                    arcade.color.WHITE,
                    20,
                    bold=True
                )
                
                # Draw instructions
                arcade.draw_text(
                    "Arrow Keys / Mouse to Move",
                    SCREEN_WIDTH // 2,
                    SCREEN_HEIGHT - 30,
                    arcade.color.WHITE,
                    14,
                    anchor_x="center"
                )
            else:
                # Game over screen
                arcade.draw_text(
                    "GAME OVER",
                    SCREEN_WIDTH // 2,
                    SCREEN_HEIGHT // 2 + 50,
                    arcade.color.WHITE,
                    54,
                    anchor_x="center",
                    bold=True
                )
                
                arcade.draw_text(
                    f"Final Score: {self.model.score}",
                    SCREEN_WIDTH // 2,
                    SCREEN_HEIGHT // 2,
                    arcade.color.WHITE,
                    24,
                    anchor_x="center"
                )
                
                arcade.draw_text(
                    "Press SPACE to restart",
                    SCREEN_WIDTH // 2,
                    SCREEN_HEIGHT // 2 - 50,
                    arcade.color.WHITE,
                    20,
                    anchor_x="center"
                )
        
        def on_update(self, delta_time: float) -> None:
            """
            Update game logic.
            
            Args:
                delta_time: Time since last update
            """
            if self.model:
                self.model.update(delta_time)
        
        def on_key_press(self, key: int, modifiers: int) -> None:
            """
            Handle key press events.
            
            Args:
                key: Key code
                modifiers: Modifier keys held
            """
            if self.model is None:
                return
            
            # Restart on SPACE when game over
            if self.model.game_over and key == arcade.key.SPACE:
                self.setup()
                return
            
            # Player movement
            if key == arcade.key.LEFT:
                self.model.set_player_velocity(-PLAYER_SPEED)
            elif key == arcade.key.RIGHT:
                self.model.set_player_velocity(PLAYER_SPEED)
        
        def on_key_release(self, key: int, modifiers: int) -> None:
            """
            Handle key release events.
            
            Args:
                key: Key code
                modifiers: Modifier keys held
            """
            if self.model is None:
                return
            
            # Stop player movement
            if key in (arcade.key.LEFT, arcade.key.RIGHT):
                self.model.set_player_velocity(0)
        
        def on_mouse_motion(self, x: float, y: float, dx: float, dy: float) -> None:
            """
            Handle mouse motion for player movement.
            
            Args:
                x: Mouse x position
                y: Mouse y position
                dx: Change in x
                dy: Change in y
            """
            if self.model and not self.model.game_over:
                self.model.move_player_to(x)


def run_headless(seed: int = 42, duration: float = 10.0) -> None:
    """
    Run the game in headless mode (no graphics).
    
    Useful for CI testing and debugging.
    
    Args:
        seed: Random seed
        duration: How long to run in seconds
    """
    print("Running Cat Defense in headless mode...")
    print(f"Seed: {seed}, Duration: {duration}s")
    print()
    
    model = CatDefenseModel(seed=seed)
    dt = 1.0 / 60.0  # 60 FPS
    time = 0.0
    
    while time < duration and not model.game_over:
        model.update(dt)
        time += dt
        
        # Print status every second
        if int(time) != int(time - dt):
            print(f"Time: {time:.1f}s | Score: {model.score} | Enemies: {len(model.enemies)}")
    
    print()
    print("=" * 50)
    if model.game_over:
        print(f"GAME OVER at {time:.2f}s")
    else:
        print(f"Simulation complete at {time:.2f}s")
    print(f"Final Score: {model.score}")
    print(f"Enemies remaining: {len(model.enemies)}")
    print("=" * 50)


def main() -> None:
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Cat Defense - Dodge falling enemies!")
    parser.add_argument("--headless", action="store_true", help="Run in headless mode (no graphics)")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility")
    parser.add_argument("--duration", type=float, default=10.0, help="Duration for headless mode (seconds)")
    
    args = parser.parse_args()
    
    if args.headless or not ARCADE_AVAILABLE:
        run_headless(seed=args.seed, duration=args.duration)
    else:
        window = CatDefense(seed=args.seed)
        arcade.run()


if __name__ == "__main__":
    main()
