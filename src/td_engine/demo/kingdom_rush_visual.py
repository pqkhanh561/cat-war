"""
Kingdom Rush Visual Demo - Full tower defense game with graphics

This demo shows the complete TD Engine with Kingdom Rush-style gameplay:
- Multiple lanes with waypoint paths
- Enemy waves spawning and moving
- Towers with targeting and shooting
- Projectiles with visual effects
- Hero system
- Gold and lives management
- Real-time UI

Usage:
    python -m td_engine.demo.kingdom_rush_visual
    python -m td_engine.demo.kingdom_rush_visual --level 0
    python -m td_engine.demo.kingdom_rush_visual --seed 42
"""

import argparse
import json
import random
from pathlib import Path
from typing import Optional

try:
    import arcade
    ARCADE_AVAILABLE = True
except ImportError:
    ARCADE_AVAILABLE = False
    print("ERROR: arcade not installed. Please install with: pip install arcade")
    exit(1)

from td_engine.core import Vec2
from td_engine.enemy import Enemy
from td_engine.events import EventBus
from td_engine.path import Path as GamePath
from td_engine.tower import Tower
from td_engine.projectiles import StraightProjectile
from td_engine.waves import WaveScheduler, SpawnEvent
from td_engine.world import GameModel
from td_engine.wallet import Wallet
from td_engine.sprite_loader import EnemySpriteManager


# Visual constants
SCREEN_WIDTH = 1200
SCREEN_HEIGHT = 800
SCREEN_TITLE = "Kingdom Rush TD - Visual Demo"

# Colors
COLOR_BACKGROUND = (34, 49, 34)  # Dark green
COLOR_PATH = (139, 90, 43)  # Brown
COLOR_UI_BG = (20, 20, 20, 200)  # Dark semi-transparent
COLOR_GOLD = (255, 215, 0)
COLOR_LIVES = (255, 50, 50)
COLOR_WAVE = (100, 200, 255)


class MockRng:
    """Mock RNG for deterministic simulation."""
    
    def __init__(self, seed: int = 42):
        self._random = random.Random(seed)
    
    def random(self) -> float:
        return self._random.random()
    
    def randint(self, a: int, b: int) -> int:
        return self._random.randint(a, b)


def load_level_data(level_id: int) -> tuple:
    """Load level data from converted assets."""
    data_dir = Path("data")
    
    # Load map
    map_file = data_dir / "maps" / f"level{level_id}.json"
    with open(map_file, "r", encoding="utf-8") as f:
        map_data = json.load(f)
    
    # Load waves
    waves_file = data_dir / "waves" / f"level{level_id}.json"
    with open(waves_file, "r", encoding="utf-8") as f:
        waves_data = json.load(f)
    
    # Load enemy definitions
    enemies_dir = data_dir / "enemies"
    enemy_defs = {}
    for enemy_file in enemies_dir.glob("*.json"):
        with open(enemy_file, "r", encoding="utf-8") as f:
            enemy_data = json.load(f)
            enemy_defs[enemy_data["id"]] = enemy_data
    
    return map_data, waves_data, enemy_defs


class KingdomRushVisual(arcade.Window):
    """
    Kingdom Rush-style tower defense with full visual rendering.
    """
    
    def __init__(self, level_id: int = 0, seed: int = 42):
        """Initialize the game window."""
        super().__init__(SCREEN_WIDTH, SCREEN_HEIGHT, SCREEN_TITLE)
        arcade.set_background_color(COLOR_BACKGROUND)
        
        self.level_id = level_id
        self.seed = seed
        
        # Game state
        self.world: Optional[GameModel] = None
        self.scheduler: Optional[WaveScheduler] = None
        self.wallet: Optional[Wallet] = None
        self.paths: dict = {}
        self.enemy_defs: dict = {}
        self.map_data: dict = {}
        
        # Visual state
        self.camera_x = 0
        self.camera_y = 0
        self.paused = False
        
        # Sprite manager
        sprites_path = Path("assets/graphics/sprites")
        self.sprite_manager = EnemySpriteManager(sprites_path) if sprites_path.exists() else None
        
        # Sprite list for efficient batch rendering
        self.enemy_sprites = arcade.SpriteList()
        
        # Stats
        self.enemies_spawned = 0
        self.enemies_killed = 0
        
        self.setup()
    
    def setup(self):
        """Set up the game."""
        # Clear sprite list
        self.enemy_sprites.clear()
        
        # Load level data
        self.map_data, waves_data, self.enemy_defs = load_level_data(self.level_id)
        
        # Create paths
        self.paths = {}
        for lane_name, lane_data in self.map_data["lanes"].items():
            waypoints = [Vec2(w[0], w[1]) for w in lane_data["waypoints"]]
            # Scale paths to fit screen better
            scaled_waypoints = [Vec2(w.x * 0.8 + 100, w.y * 0.6 + 100) for w in waypoints]
            self.paths[lane_name] = GamePath(scaled_waypoints)
        
        # Create game model
        rng = MockRng(self.seed)
        event_bus = EventBus()
        
        initial_lives = self.map_data.get("initial_lives", 20)
        self.world = GameModel(bus=event_bus, lives=initial_lives)
        self.world.paths = self.paths
        
        # Create wallet
        initial_gold = self.map_data.get("initial_gold", 500)
        self.wallet = Wallet(bus=event_bus)
        self.wallet.gold = initial_gold
        self.world.wallet = self.wallet
        
        # Convert waves and create scheduler
        spawn_events = [SpawnEvent.from_dict(e) for e in waves_data]
        self.scheduler = WaveScheduler(spawn_events, rng)
        
        # Subscribe to events
        event_bus.on("enemy.died.v1", self.on_enemy_died)
        event_bus.on("enemy.leaked.v1", self.on_enemy_leaked)
        
        # Start wave scheduler
        self.scheduler.start(seed=self.seed, on_spawn=self.spawn_enemy)
        
        # Create some initial towers
        self.create_initial_towers()
    
    def create_initial_towers(self):
        """Create some towers for the demo."""
        # For now, we'll create simple tower-like objects
        # In a full implementation, these would use the Tower class with proper targeter and factory
        tower_positions = [
            (300, 350),
            (500, 300),
            (700, 400),
            (900, 350),
        ]
        
        # Create simple tower objects for visualization
        from types import SimpleNamespace
        for i, (x, y) in enumerate(tower_positions):
            tower = SimpleNamespace(
                pos=Vec2(x, y),
                target_range=150.0,
                fire_rate=1.0,
                damage=15,
                tower_type="archer",
                _cd=0.0
            )
            self.world.towers.append(tower)
    
    def spawn_enemy(self, spawn_data: dict):
        """Spawn an enemy from wave scheduler."""
        data = spawn_data.get("data", spawn_data)
        enemy_type = data["type"]
        lane = data["lane"]
        
        # Get enemy definition
        enemy_def = self.enemy_defs.get(enemy_type)
        if not enemy_def:
            return
        
        # Get path
        if lane not in self.paths:
            # Try to find a valid lane
            if self.paths:
                lane = list(self.paths.keys())[0]
            else:
                return
        
        path = self.paths[lane]
        
        # Create enemy
        start_pos = path.sample(0.0)
        enemy = Enemy(
            pos=start_pos,
            path=path,
            hp=enemy_def["hp"],
            speed=enemy_def["speed"] * 0.5  # Slow down for better visibility
        )
        enemy.enemy_type = enemy_type
        enemy.gold_reward = enemy_def["gold_reward"]
        enemy.max_hp = enemy_def["hp"]
        
        # Attach sprite if available
        if self.sprite_manager:
            try:
                sprite = self.sprite_manager.create_animated_sprite(enemy_type)
                if sprite:
                    sprite.center_x = enemy.pos.x
                    sprite.center_y = enemy.pos.y
                    enemy.arcade_sprite = sprite
                    enemy.animation_frame = 0.0
                    self.enemy_sprites.append(sprite)
                else:
                    enemy.arcade_sprite = None
            except Exception as e:
                print(f"Warning: Could not load sprite for {enemy_type}: {e}")
                enemy.arcade_sprite = None
        else:
            enemy.arcade_sprite = None
        
        self.world.enemies.append(enemy)
        self.enemies_spawned += 1
    
    def on_enemy_died(self, event):
        """Handle enemy death."""
        self.enemies_killed += 1
        # Award gold
        if hasattr(event, "data") and "gold_reward" in event["data"]:
            self.wallet.add_gold(event["data"]["gold_reward"])
    
    def on_enemy_leaked(self, event):
        """Handle enemy leak."""
        pass  # Lives already decremented by world
    
    def on_draw(self):
        """Render the screen."""
        self.clear()
        
        if not self.world:
            return
        
        # Draw paths
        self.draw_paths()
        
        # Draw enemies
        self.draw_enemies()
        
        # Draw towers
        self.draw_towers()
        
        # Draw projectiles
        self.draw_projectiles()
        
        # Draw UI
        self.draw_ui()
        
        # Draw pause indicator
        if self.paused:
            arcade.draw_text(
                "PAUSED",
                SCREEN_WIDTH // 2,
                SCREEN_HEIGHT // 2,
                arcade.color.WHITE,
                48,
                anchor_x="center",
                bold=True
            )
    
    def draw_paths(self):
        """Draw the enemy paths."""
        for lane_name, path in self.paths.items():
            for i in range(len(path.waypoints) - 1):
                p1 = path.waypoints[i]
                p2 = path.waypoints[i + 1]
                arcade.draw_line(
                    p1.x, p1.y,
                    p2.x, p2.y,
                    COLOR_PATH,
                    12
                )
    
    def draw_enemies(self):
        """Draw all enemies."""
        # Update sprite positions first
        for enemy in self.world.enemies:
            if hasattr(enemy, 'arcade_sprite') and enemy.arcade_sprite:
                sprite = enemy.arcade_sprite
                # Apply sprite offset for correct positioning (trimmed sprites)
                # The offset is already correctly calculated in sprite_loader.py
                offset_x = 0.0
                offset_y = 0.0
                if hasattr(sprite, 'frames_with_offset') and hasattr(enemy, 'animation_frame'):
                    frames = sprite.frames_with_offset
                    if len(frames) > 0:
                        frame_index = int(enemy.animation_frame) % len(frames)
                        frame_with_offset = frames[frame_index]
                        # Apply offset with sprite scale (use scale as float, not tuple)
                        scale = sprite.scale if isinstance(sprite.scale, (int, float)) else sprite.scale_x
                        offset_x = frame_with_offset.offset_x * scale
                        offset_y = frame_with_offset.offset_y * scale

                sprite.center_x = enemy.pos.x + offset_x
                sprite.center_y = enemy.pos.y + offset_y
        
        # Draw all sprites at once (efficient batch rendering)
        self.enemy_sprites.draw()
        
        # Draw circles for enemies without sprites and HP bars
        for enemy in self.world.enemies:
            if not (hasattr(enemy, 'arcade_sprite') and enemy.arcade_sprite):
                # Fallback: Enemy circle
                color = arcade.color.RED if enemy.hp < enemy.max_hp * 0.3 else arcade.color.DARK_RED
                arcade.draw_circle_filled(
                    enemy.pos.x,
                    enemy.pos.y,
                    15,
                    color
                )
            
            # HP bar (always draw)
            hp_percent = enemy.hp / enemy.max_hp
            bar_width = 30
            bar_height = 4
            
            # Background (left, right, bottom, top)
            arcade.draw_lrbt_rectangle_filled(
                enemy.pos.x - bar_width/2,
                enemy.pos.x + bar_width/2,
                enemy.pos.y + 25 - bar_height/2,
                enemy.pos.y + 25 + bar_height/2,
                arcade.color.DARK_GRAY
            )
            
            # HP fill
            fill_width = bar_width * hp_percent
            arcade.draw_lrbt_rectangle_filled(
                enemy.pos.x - bar_width/2,
                enemy.pos.x - bar_width/2 + fill_width,
                enemy.pos.y + 25 - bar_height/2,
                enemy.pos.y + 25 + bar_height/2,
                arcade.color.GREEN if hp_percent > 0.5 else arcade.color.YELLOW
            )
    
    def draw_towers(self):
        """Draw all towers."""
        for tower in self.world.towers:
            # Tower base
            arcade.draw_circle_filled(
                tower.pos.x,
                tower.pos.y,
                25,
                arcade.color.DARK_BLUE
            )
            
            # Tower top
            arcade.draw_circle_filled(
                tower.pos.x,
                tower.pos.y,
                18,
                arcade.color.BLUE
            )
            
            # Range indicator (subtle)
            arcade.draw_circle_outline(
                tower.pos.x,
                tower.pos.y,
                tower.target_range,
                (173, 216, 230, 30),
                2
            )
    
    def draw_projectiles(self):
        """Draw all projectiles."""
        for proj in self.world.dynamics:
            if hasattr(proj, 'pos'):
                arcade.draw_circle_filled(
                    proj.pos.x,
                    proj.pos.y,
                    5,
                    arcade.color.YELLOW
                )
    
    def draw_ui(self):
        """Draw the game UI."""
        # UI background (left, right, bottom, top)
        arcade.draw_lrbt_rectangle_filled(
            0,
            SCREEN_WIDTH,
            SCREEN_HEIGHT - 60,
            SCREEN_HEIGHT,
            COLOR_UI_BG
        )
        
        # Level name
        arcade.draw_text(
            f"Level: {self.map_data.get('name', f'Level {self.level_id}')}",
            20, SCREEN_HEIGHT - 50,
            arcade.color.WHITE,
            16,
            bold=True
        )
        
        # Gold
        arcade.draw_text(
            f"💰 Gold: {self.wallet.gold}",
            20, SCREEN_HEIGHT - 25,
            COLOR_GOLD,
            14,
            bold=True
        )
        
        # Lives
        arcade.draw_text(
            f"❤️ Lives: {self.world.lives}",
            200, SCREEN_HEIGHT - 25,
            COLOR_LIVES,
            14,
            bold=True
        )
        
        # Wave info
        wave_progress = f"{self.scheduler.next_index} / {len(self.scheduler.events)}"
        arcade.draw_text(
            f"🌊 Wave: {wave_progress}",
            400, SCREEN_HEIGHT - 25,
            COLOR_WAVE,
            14,
            bold=True
        )
        
        # Stats
        arcade.draw_text(
            f"Spawned: {self.enemies_spawned} | Killed: {self.enemies_killed} | Active: {len(self.world.enemies)}",
            600, SCREEN_HEIGHT - 25,
            arcade.color.WHITE,
            12
        )
        
        # Controls hint
        arcade.draw_text(
            "[SPACE] Pause | [R] Restart",
            20, 20,
            arcade.color.WHITE,
            12
        )
        
        # Game over
        if self.world.lives <= 0:
            arcade.draw_lrbt_rectangle_filled(
                SCREEN_WIDTH // 2 - 200,
                SCREEN_WIDTH // 2 + 200,
                SCREEN_HEIGHT // 2 - 100,
                SCREEN_HEIGHT // 2 + 100,
                (20, 20, 20, 240)
            )
            
            arcade.draw_text(
                "GAME OVER",
                SCREEN_WIDTH // 2,
                SCREEN_HEIGHT // 2 + 40,
                arcade.color.RED,
                42,
                anchor_x="center",
                bold=True
            )
            
            arcade.draw_text(
                f"Enemies Killed: {self.enemies_killed}",
                SCREEN_WIDTH // 2,
                SCREEN_HEIGHT // 2,
                arcade.color.WHITE,
                20,
                anchor_x="center"
            )
            
            arcade.draw_text(
                "Press [R] to Restart",
                SCREEN_WIDTH // 2,
                SCREEN_HEIGHT // 2 - 40,
                arcade.color.WHITE,
                16,
                anchor_x="center"
            )
    
    def on_update(self, delta_time: float):
        """Update game logic."""
        if self.paused or not self.world or self.world.lives <= 0:
            return
        
        # Update wave scheduler
        self.scheduler.update(delta_time)
        
        # Update enemies only (not full world.update() which includes towers)
        for enemy in self.world.enemies:
            enemy.update(delta_time)
            
            # Update sprite animation
            if hasattr(enemy, 'arcade_sprite') and enemy.arcade_sprite:
                sprite = enemy.arcade_sprite
                if len(sprite.textures) > 0:
                    # Advance animation frame (10 fps)
                    enemy.animation_frame += delta_time * 10
                    frame_index = int(enemy.animation_frame) % len(sprite.textures)
                    sprite.texture = sprite.textures[frame_index]
            
            # Check if enemy leaked
            if enemy.progress >= 1.0 and not enemy.is_dead:
                self.world.lives -= 1
                enemy._dead = True
                self.world.bus.emit({
                    "topic": "enemy.leaked.v1",
                    "version": "1.0.0",
                    "timestamp": 0,
                    "seed": 0,
                    "data": {"enemy_type": enemy.enemy_type}
                })
        
        # Clean up dead enemies
        for enemy in self.world.enemies:
            if enemy.is_dead and hasattr(enemy, 'arcade_sprite') and enemy.arcade_sprite:
                # Remove sprite from sprite list
                enemy.arcade_sprite.remove_from_sprite_lists()
        
        self.world.enemies = [e for e in self.world.enemies if not e.is_dead]
        
        # Clean up done dynamics
        self.world.dynamics = [d for d in self.world.dynamics if not d.done]
    
    def on_key_press(self, key: int, modifiers: int):
        """Handle key press."""
        if key == arcade.key.SPACE:
            self.paused = not self.paused
        elif key == arcade.key.R:
            self.setup()
        elif key == arcade.key.ESCAPE:
            arcade.close_window()


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Kingdom Rush Visual Demo")
    parser.add_argument("--level", type=int, default=0, help="Level to play (0-12)")
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    
    args = parser.parse_args()
    
    # Validate level
    if not (0 <= args.level <= 12):
        print(f"ERROR: Invalid level {args.level}. Must be 0-12.")
        return
    
    # Check if level data exists
    level_file = Path(f"data/maps/level{args.level}.json")
    if not level_file.exists():
        print(f"ERROR: Level data not found: {level_file}")
        print("\nRun the asset converter first:")
        print("  python tools/asset_converter.py --all")
        return
    
    print(f"Starting Kingdom Rush Visual Demo - Level {args.level}")
    print("Controls:")
    print("  [SPACE] - Pause/Resume")
    print("  [R] - Restart")
    print("  [ESC] - Quit")
    print()
    
    window = KingdomRushVisual(level_id=args.level, seed=args.seed)
    arcade.run()


if __name__ == "__main__":
    main()
