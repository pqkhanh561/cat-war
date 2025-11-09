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
[x] TICKET-001 — create package skeleton, pyproject.toml, basic CI stub.
    ✓ Created pyproject.toml, .gitignore, src/td_engine package, tests/ directory
    ✓ Installed pytest and mypy as dev dependencies
    ✓ Package installed in editable mode

[x] TICKET-002 — implement core Vec2 + Protocols + tests.
    ✓ Vec2 with add, distance_to, direction_to, operators
    ✓ IUpdatable and IDamageable protocols
    ✓ 4 passing tests

[x] TICKET-003 — implement EventBus + tests.
    ✓ Synchronous, deterministic pub-sub
    ✓ on(topic, fn) and emit(topic, payload)
    ✓ 6 passing tests

[x] TICKET-004 — implement Enemy + tests + on_death hook.
    ✓ Pathfinding with waypoints
    ✓ HP, damage, death callback
    ✓ 6 passing tests

[x] TICKET-005 — implement GameModel + tests.
    ✓ Update loop for enemies, towers, dynamics
    ✓ Automatic cleanup of dead/done entities
    ✓ 5 passing tests

[x] TICKET-006 — implement NaiveSpatialIndex + tests.
    ✓ query_circle for efficient targeting
    ✓ Filters dead enemies
    ✓ 5 passing tests

[x] TICKET-007 — implement targeting strategies + tests.
    ✓ FirstFound and Closest strategies
    ✓ Strategy pattern for extensibility
    ✓ 5 passing tests

[x] TICKET-008 — implement Tower + tests with fake projectile factory.
    ✓ Cooldown system
    ✓ Targeting and projectile spawning
    ✓ 4 passing tests

[x] TICKET-009 — implement StraightProjectile/ProjectileFactory + tests.
    ✓ Single-target projectiles
    ✓ Factory pattern for creation
    ✓ 3 passing tests

[x] TICKET-010 — implement ExplosiveProjectile/CannonFactory + demo.
    ✓ AoE damage projectiles
    ✓ CannonFactory with radius parameter
    ✓ 3 passing tests

[x] TICKET-011 — implement Wallet + demo wiring.
    ✓ Event-driven gold tracking
    ✓ Enemy death → gold increment
    ✓ Both demos functional

[x] TICKET-012 — docs + mermaid.
    ✓ Comprehensive README with architecture
    ✓ Mermaid class diagram
    ✓ Usage examples and extension guide

## Summary
- **41 tests** - all passing ✓
- **2 working demos** - minimal and projectiles ✓
- **100% task completion** ✓
- **Type hints throughout** ✓
- **SOLID principles applied** ✓