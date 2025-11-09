"""
Cat Defense Game - A simple tower defense game using Python Arcade
"""
import arcade
import random

# Constants
SCREEN_WIDTH = 1000
SCREEN_HEIGHT = 650
SCREEN_TITLE = "Cat Defense"

# Game constants
SPRITE_SCALING = 0.5


class CatDefenseGame(arcade.Window):
    """
    Main application class for the Cat Defense game.
    """

    def __init__(self):
        """Initialize the game"""
        super().__init__(SCREEN_WIDTH, SCREEN_HEIGHT, SCREEN_TITLE)

        # Set the background color
        arcade.set_background_color(arcade.color.AMAZON)

        # Game state variables
        self.player_sprite = None
        self.player_list = None
        self.enemy_list = None
        self.score = 0
        self.game_over = False

    def setup(self):
        """Set up the game here. Call this function to restart the game."""
        
        # Create sprite lists
        self.player_list = arcade.SpriteList()
        self.enemy_list = arcade.SpriteList()

        # Reset score
        self.score = 0
        self.game_over = False

        # Create player sprite
        self.player_sprite = arcade.SpriteSolidColor(50, 50, arcade.color.BLUE)
        self.player_sprite.center_x = SCREEN_WIDTH // 2
        self.player_sprite.center_y = 50
        self.player_list.append(self.player_sprite)

        # Create some initial enemies
        for i in range(5):
            enemy = arcade.SpriteSolidColor(40, 40, arcade.color.RED)
            enemy.center_x = random.randrange(SCREEN_WIDTH)
            enemy.center_y = SCREEN_HEIGHT
            enemy.change_y = -random.randrange(1, 4)
            self.enemy_list.append(enemy)

    def on_draw(self):
        """Render the screen."""
        self.clear()

        if not self.game_over:
            # Draw all sprites
            self.player_list.draw()
            self.enemy_list.draw()

            # Draw score
            arcade.draw_text(f"Score: {self.score}", 10, 20, arcade.color.WHITE, 20)
            arcade.draw_text("Use Arrow Keys to Move", SCREEN_WIDTH // 2 - 100, 
                           SCREEN_HEIGHT - 30, arcade.color.WHITE, 14)
        else:
            # Game over screen
            arcade.draw_text("GAME OVER", SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 50,
                           arcade.color.WHITE, 54, anchor_x="center")
            arcade.draw_text(f"Final Score: {self.score}", SCREEN_WIDTH // 2, 
                           SCREEN_HEIGHT // 2, arcade.color.WHITE, 24, anchor_x="center")
            arcade.draw_text("Press SPACE to restart", SCREEN_WIDTH // 2, 
                           SCREEN_HEIGHT // 2 - 50, arcade.color.WHITE, 20, anchor_x="center")

    def on_update(self, delta_time):
        """Movement and game logic"""
        
        if self.game_over:
            return

        # Update all sprites
        self.enemy_list.update()

        # Check if enemies hit the bottom
        for enemy in self.enemy_list:
            if enemy.bottom < 0:
                enemy.remove_from_sprite_lists()
                self.score += 10
                
                # Add a new enemy
                new_enemy = arcade.SpriteSolidColor(40, 40, arcade.color.RED)
                new_enemy.center_x = random.randrange(SCREEN_WIDTH)
                new_enemy.center_y = SCREEN_HEIGHT
                new_enemy.change_y = -random.randrange(1, 4)
                self.enemy_list.append(new_enemy)

        # Check for collisions with player
        hit_list = arcade.check_for_collision_with_list(self.player_sprite, self.enemy_list)
        if len(hit_list) > 0:
            self.game_over = True

    def on_key_press(self, key, modifiers):
        """Called whenever a key is pressed."""
        
        if self.game_over and key == arcade.key.SPACE:
            self.setup()
            return

        if key == arcade.key.LEFT:
            self.player_sprite.change_x = -5
        elif key == arcade.key.RIGHT:
            self.player_sprite.change_x = 5

    def on_key_release(self, key, modifiers):
        """Called when the user releases a key."""
        
        if key == arcade.key.LEFT or key == arcade.key.RIGHT:
            self.player_sprite.change_x = 0

    def on_mouse_motion(self, x, y, dx, dy):
        """Handle mouse motion for player movement"""
        if not self.game_over:
            self.player_sprite.center_x = x


def main():
    """Main function"""
    window = CatDefenseGame()
    window.setup()
    arcade.run()


if __name__ == "__main__":
    main()
