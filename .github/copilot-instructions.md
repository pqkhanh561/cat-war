✅ COMPLETED: Headless, SOLID tower-defense engine in Python

This project implements a complete, headless tower-defense engine following SOLID principles.
All 12 tasks from the original specification have been implemented and tested.

## What's Implemented

Repo & environment (task 0)

Task 0 — Init repo & dev environment

Create a git repo with branch main.

Create files: pyproject.toml, README.md, .gitignore.

Use Python 3.11+; add dev dependencies: pytest, mypy (optional).

Create src/td_engine package with __init__.py.

Create tests/ directory.

Why: baseline reproducible environment.

Test: pytest runs and shows 0 tests.

Acceptance: repo scaffolded, CI stub (optional) added.

Core design & package layout (task 1)

Task 1 — Files & package layout
Create this structure:

src/td_engine/
  core.py
  events.py
  world.py
  enemy.py
  tower.py
  spatial.py
  targeting.py
  projectiles.py
  factories.py
  wallet.py
  demo/
    demo_minimal.py
    demo_projectiles.py
tests/
  test_enemy.py
  test_tower.py
  test_projectiles.py


Why: consistent place for code and demos.

Test: python -c "import td_engine; print('ok')" succeeds.

Acceptance: files present and importable.

Interfaces & Vec2 (task 2)

Task 2 — core.py

Implement Vec2 dataclass with small helpers.

Implement IUpdatable and IDamageable Protocols (typing.Protocol).

Keep slots=True on dataclasses where helpful.

Code sketch:

# core.py
from dataclasses import dataclass
from typing import Protocol

@dataclass(slots=True)
class Vec2:
    x: float
    y: float
    def add(self, dx, dy): return Vec2(self.x+dx, self.y+dy)

class IUpdatable(Protocol):
    def update(self, dt: float) -> None: ...

class IDamageable(Protocol):
    def apply_damage(self, amount: float, kind: str = "physical") -> None: ...
    @property
    def is_dead(self) -> bool: ...


Why: minimal, stable surface for model.

Test: add unit test that Vec2.add returns expected vector.

Acceptance: mypy (optional) no critical issues.

EventBus (task 3)

Task 3 — events.py

Implement EventBus with on(topic, fn) and emit(topic, payload=None).

Test: unit test: subscribe to "x", emit payload, ensure subscriber called.

Acceptance: Event delivery is synchronous and deterministic.

Enemy (task 4)

Task 4 — enemy.py

Implement Enemy dataclass:

fields: pos: Vec2, hp: float, speed: float, path: list[Vec2], waypoint: int, _dead, on_death: Optional[callable].

methods: is_dead property, apply_damage(amount, kind), update(dt) that advances along path.

Why: core actor in simulation.

Test: test update moves Enemy along waypoints and apply_damage triggers on_death.

Acceptance: enemy movement is deterministic; death triggers callback.

World (task 5)

Task 5 — world.py

Implement GameModel:

holds lists: enemies, towers, dynamics

add_dynamic(u),

update(dt) loops over groups and cleans up dead/done items,

accept injected EventBus in constructor.

Why: single tick loop; headless simulation.

Test: world adds enemy & tower; update calls their update.

Acceptance: dynamic cleanup removes done projectiles and dead enemies after update.

Naive spatial index (task 6)

Task 6 — spatial.py

Implement NaiveSpatialIndex with query_circle(center, radius) returning generator of live targets.

It must accept a reference to world.enemies (or any list).

Why: seam for performance improvements.

Test: query_circle returns exact set of enemies in distance.

Acceptance: passes unit tests for presence/absence cases.

Targeting strategies (task 7)

Task 7 — targeting.py

Implement FirstFound and Closest classes with pick(origin, radius, candidates).

Why: Open/Closed Strategy pattern.

Test: unit tests for both strategies on small candidate lists.

Acceptance: behavior deterministic and consistent.

Tower (task 8)

Task 8 — tower.py

Implement Tower dataclass:

fields: pos, range, fire_rate, damage, targeter, space, projectiles, _cd.

update(dt): cooldown, query space.query_circle, pick, spawn projectile via projectiles.spawn(...).

Why: core action system.

Test: with fake space and fake projectile_factory, ensure spawn called at right rate.

Acceptance: cooldown logic correct and correct call to projectile factory.

Projectiles & Factories (task 9)

Task 9 — projectiles.py & factories.py

StraightProjectile (pos, target, speed, damage, done) with update(dt) moving toward target and applying apply_damage on arrival.

ExplosiveProjectile with radius and _explode() that loops world.enemies (read-only) and applies area damage.

ProjectileFactory and CannonFactory classes in factories.py (or projectiles.py) responsible for spawn(origin, target, damage, **kwargs).

Why: separate travel behavior and spawning logic.

Test: simulate frames until StraightProjectile hits and reduces enemy HP; simulate ExplosiveProjectile affecting multiple enemies.

Acceptance: projectiles mark done correctly; world.add_dynamic is used to register them.

Wallet & Event wiring (task 10)

Task 10 — wallet.py

Implement Wallet subscribing to "enemy.died" to add gold per enemy.

Wiring: when creating Enemy, inject on_death=lambda e: bus.emit("enemy.died", e).

Test: create world + bus + wallet + enemy (hooked), kill enemy, assert wallet gold increased.

Acceptance: wallet reacts to event bus only; Enemy doesn't access wallet.

Demo scripts (task 11)

Task 11 — demos

demo/demo_minimal.py: minimal world with one enemy + one tower using instant damage or straight projectile. Run headless and print status at end.

demo/demo_projectiles.py: demo with multiple enemies, archer (single-target) and cannon (AoE), show wallet gold at end.

Why: quick visual proof of correctness when running in terminal.

Test: run demos and assert expected numbers (e.g., gold >= 0; some enemies killed).

Acceptance: demos run in plain Python and show expected outputs.

Unit tests (task 12)

Task 12 — tests

test_enemy.py: movement & death callback.

test_tower.py: cooldown & spawn invocation.

test_projectiles.py: projectile travel and damage application.

Use pytest fixtures for small dt steps and deterministic runs.

Why: ensure refactoring safety.

Acceptance: all tests pass on pytest.

Documentation & diagrams (task 13)

Task 13 — README + mermaid

Add README: how to run demos, test, architecture notes (model/view separation).

Add diagram/mermaid-class-diagram.mmd containing the Mermaid class diagram you approved.

Why: onboarding and future contributors.

Acceptance: README contains run/test instructions.

Style, SOLID & PR guidance (task 14)

Task 14 — coding rules & PR checklist

Keep methods small; adhere to SOLID described earlier.

Use composition over inheritance where possible.

Each PR must:

implement one task,

include tests,

include a short CHANGELOG entry or PR description,

have a passing test run.

Why: maintainability.

Acceptance: PR merged with tests passing.

Optional: performance & next steps (task 15+)

Pick one to implement after basics:

Uniform grid spatial index: implement UniformGridSpatialIndex with same .query_circle() API.

Status effects: implement StatusEffect objects that attach to Enemy (slow, stun, DOT).

Wave scheduler: implement a simple JSON wave DSL with timing and spacing.

Arcade view: build view/arcade_adapter.py to map entities to sprites.

How the agent should run / test locally

Install dev deps: python -m pip install -e .[dev] if using editable install.

Run tests: pytest -q.

Run demo: python src/td_engine/demo/demo_projectiles.py.

Lint/type-check (optional): mypy src/td_engine.

Expected demo console output (example):

Ticking 10s at 60Hz...
Remaining enemies: 2
Wallet gold: 30


# Task checklist
Goal

Add a playable Cat Defense mini-game (Arcade window) that uses the engine’s model/view seams or simple standalone code if you prefer minimal changes. Controls: arrow keys / mouse horizontal move, SPACE to restart. Gameplay: red enemies fall; each that reaches bottom gives +10 points; collision with player = game over; new enemies spawn as old ones pass. Visual: green background, blue player at bottom, red enemies, score at top-left.

Overall approach (recommended)

Implement a separate demo app: src/td_engine/demo/cat_defense.py. Keep model logic headless where possible; view uses arcade.

Reuse existing primitives where appropriate: Vec2, GameModel, IUpdatable, EventBus. If those are heavy, create a lightweight local loop inside the demo.

Provide fallback if Arcade is not available: a headless simulation mode (for CI/tests).

Add unit tests for spawn/collision/score/restart logic (headless).

Add README snippet describing controls and run command.

Tickets for the AI agent
TICKET-CD-001 — Create demo entrypoint

What

Add src/td_engine/demo/cat_defense.py containing a full Arcade app class CatDefense(arcade.Window) (or arcade.View depending on style) with setup(), on_draw(), on_update(dt), on_key_press(), on_mouse_motion().

Why

Isolated demo, safe to run locally.

How to test

On machine with Arcade installed, run python -m td_engine.demo.cat_defense.

Acceptance

App opens a window, shows green background, player sprite at bottom, no crash.

Implementation notes

Use small placeholder sprites (can use graphics/ui/misc/Default@2x.png or draw simple colored rectangles/circles).

Command-line flags: --headless toggles non-Arcade unit-run mode.

TICKET-CD-002 — Player class & controls

What

Implement CatPlayer model + view:

Model fields: pos: Vec2, speed: float, width: float.

Methods: move_left(dt), move_right(dt), set_x(x), get_bbox() or radius.

In the Arcade demo map keys/mouse to CatPlayer.set_x() or velocity.

Why

Implements arrow keys & mouse control.

How to test

Manual: arrow keys move sprite; mouse moves horizontally; player clamped to screen.

Acceptance

Player moves left/right smoothly; stays inside screen bounds.

Implementation snippet
```
# in demo file
player_x = screen_width // 2
player_width = 48
def on_mouse_motion(self, x, y, dx, dy): self.player.set_x(x)
def on_key_press(self, key, mod): if key==arcade.key.LEFT: self.player.vx = -speed
# on_key_release set vx=0
```
TICKET-CD-003 — Enemy spawning & lifecycle

What

Implement FallingEnemy model and spawn system:

Fields: pos: Vec2, speed: float, radius.

Spawn logic: maintain max_enemies_on_screen or spawn each time an enemy reaches bottom (per your gameplay note: "New enemies spawn as old ones pass").

When enemy y <= 0 (bottom), increment score by +10 and respawn a new enemy at top with random x and speed in range.

Why

Core gameplay loop: falling enemies and scoring.

How to test

Headless test: run world.update(dt) N ticks and assert score increments when enemy passes bottom.

Acceptance

Each enemy that reaches bottom increases score by 10 and is replaced.

Implementation notes

Use random seeded via IRng or fixed for tests.

For visual: draw red circles or use graphics/sprites/enemies/... if available.

TICKET-CD-004 — Collision detection & game over

What

Detect collision between player and enemy using simple circle-rect or circle-circle collision.

On collision: set game_over=True; stop movement updates; show "Game Over — press SPACE to restart".

Why

Gameplay rule: enemy hitting player ends game.

How to test

Headless unit test: position enemy to collide and call update -> game_over True.

Acceptance

Collision triggers game over, stops spawning; pressing SPACE restarts game (score=0, enemies reset).

Implementation snippet

def collides(player, enemy):
    dx = player.x - enemy.x
    dy = player.y - enemy.y
    return dx*dx + dy*dy <= (player.radius + enemy.radius)**2

TICKET-CD-005 — Scoring & UI

What

Add score integer to demo; draw text at top-left showing current score.

When enemy reaches bottom: score += 10.

Show "Game Over" text centered when game_over.

Why

Player feedback and progress.

How to test

Headless test: simulate enemy passes and assert score increments; assert UI text exists (or accept via console).

Acceptance

Score is visible in UI and updated properly.

TICKET-CD-006 — Restart logic & SPACE handling

What

On pressing SPACE when game_over, call setup() or reset() to clear enemies, reset score, and resume.

Why

Restart control.

How to test

Simulate game over in headless test, call on_key_press(SPACE), assert game restarted.

Acceptance

Game restarts and behaves identically to a fresh run.

TICKET-CD-007 — Headless test harness

What

Create tests/test_cat_defense.py with headless versions of game functions:

Create model-only CatDefenseModel with player, list enemies, score, update(dt), on_key_press.

Tests: spawn & pass bottom => score; collision => game_over; restart resets state.

Why

Enable automated CI tests without Arcade.

How to test

pytest tests/test_cat_defense.py should pass in CI.

Acceptance

All tests pass headless.

TICKET-CD-008 — Visual polish & assets (optional)

What

If graphics assets exist, use them for sprites; otherwise draw simple colored shapes.

Add sound SFX: play a short "pass" sound when enemy reaches bottom and "hit" sound on collision (use simpleaudio or Arcade sound if available). Use headless mock for CI.

Why

Improve player experience.

How to test

Manual run with --assets flag. Headless tests ignore sound.

Acceptance

Sounds play when assets present; headless mode logs events instead.

TICKET-CD-009 — Documentation & README

What

Add docs/CAT_DEFENSE.md and update main README with instructions:

how to run: python -m td_engine.demo.cat_defense

controls: left/right, mouse, SPACE restart

options: --headless, --assets, --seed=123

Why

Developer + QA clarity.

Acceptance

README contains run instructions and control mapping.

Implementation details & sample code (concise)

A minimal model-only class (headless):
```
# src/td_engine/demo/cat_defense_model.py
from td_engine.core import Vec2
import random

class CatDefenseModel:
    def __init__(self, width=800, height=600, seed=1):
        self.width, self.height = width, height
        self.player = SimpleNamespace(x=width//2, y=50, radius=24, speed=400)
        self.enemies = []
        self.score = 0
        self.game_over = False
        self.rng = random.Random(seed)
        for _ in range(3):
            self._spawn_enemy()

    def _spawn_enemy(self):
        x = self.rng.randint(20, self.width-20)
        y = self.height + self.rng.randint(0, 200)
        speed = self.rng.uniform(80, 200)
        self.enemies.append(SimpleNamespace(x=x, y=y, radius=18, speed=speed))

    def update(self, dt):
        if self.game_over: return
        for e in list(self.enemies):
            e.y -= e.speed * dt
            if e.y <= 0:
                self.score += 10
                self.enemies.remove(e)
                self._spawn_enemy()
            elif (self._collide(e)):
                self.game_over = True

    def _collide(self, e):
        dx = self.player.x - e.x; dy = self.player.y - e.y
        return dx*dx + dy*dy <= (self.player.radius + e.radius)**2

    def move_player_to(self, x):
        self.player.x = max(self.player.radius, min(self.width-self.player.radius, x))

    def restart(self):
        self.__init__(self.width, self.height, seed=self.rng.seed)

```
Arcade view will wrap this model and draw shapes or sprites.

Tests to implement (headless)

Add tests/test_cat_defense.py:

test_enemy_pass_increments_score(): spawn enemy just above bottom, call update(dt) until pass, assert score +10 and enemy replaced.

test_collision_triggers_game_over(): place enemy overlapping player, call update(1/60), assert game_over.

test_restart_resets_state(): set game_over=True, call restart(), assert game_over is False and score == 0.

Prioritization & timeline for agent

Implement headless model + tests (TICKET-CD-003, CD-004, CD-007). — High

Add demo Arcade window & controls (CD-001, CD-002, CD-005, CD-006). — Medium

Assets & sounds optional (CD-008). — Low

Docs and README (CD-009). — Low

Acceptance criteria (overall)

Headless tests pass on CI.

Running python -m td_engine.demo.cat_defense opens an Arcade window showing green background, blue player, red falling enemies, score top-left.

Arrow keys and mouse move player; SPACE restarts on game over.

Each enemy that passes bottom increases score by 10 and is replaced.

Collision sets game_over and stops updates.