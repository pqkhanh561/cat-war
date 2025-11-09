# 🏰 Implementation Instructions — Kingdom Rush Gameplay (v2)

This document defines the implementation plan and coding standards for extending the **TD Engine** into a full **Kingdom Rush–style** tower defense game.

It serves as the master task guide for your coding AI agent. Each task is a self-contained ticket with files, purpose, and acceptance tests.

---

## ⚙️ Global Rules

* **Language**: Python 3.11+
* **Project Root**: `src/td_engine`
* **Architecture**: Headless, deterministic, SOLID
* **Tests**: All gameplay logic must be testable headless with `pytest`
* **Graphics**: Only inside `src/td_engine/demo/`
* **Events**: Use `EventBus` with versioned payloads (fields: `topic`, `version`, `timestamp`, `seed`, `data`)
* **Randomness**: Always deterministic — use `IRng` or seeded `random.Random`
* **Each Ticket = One PR**

  * Implement one task
  * Include unit tests
  * Add CHANGELOG line
  * Pass `pytest`

---

## 🧱 Project Structure

```
src/td_engine/
  core.py
  events.py
  world.py
  enemy.py
  tower.py
  path.py
  spatial.py
  targeting.py
  projectiles.py
  factories.py
  wallet.py
  status.py
  waves.py
  map.py
  shop.py
  upgrades.py
  hero.py
  abilities.py
  demo/
    demo_minimal.py
    demo_projectiles.py
    kingdom_rush.py
tests/
  test_waves.py
  test_map.py
  test_leaks.py
  test_shop.py
  test_upgrades.py
  test_hero.py
  test_abilities.py
  test_kingdom_rush_integration.py
```

---

## 🧩 Priority 0 — Setup & Conventions

### TICKET-KR-SETUP

**Goal:** Confirm repo, protocols, utilities ready.

**Tasks**

* Ensure `core.py` defines:

  * `Vec2`
  * `IUpdatable`, `IDamageable`, `ITargetable`, `IDynamic`, `ISpatialIndex`, `IProjectileFactory`, `IRng`
* Add `utils/math.py` with `dist2(a, b)`
* Confirm `pytest` runs

**Acceptance**

```bash
python -c "import td_engine; print('ok')"
pytest
```

---

## 🌊 Priority 1 — Wave Scheduler

### TICKET-KR-001 — `src/td_engine/waves.py`

**Goal:** Spawn enemies from timed schedules (JSON DSL)

**Implementation**

* `WaveScheduler.load_from_json(path)`
* `.start(seed, on_spawn)`
* `.update(dt, time_elapsed)` emits spawn events

**Tests**
`tests/test_waves.py`

* Verify spawn times
* Deterministic with same seed

**DSL Example**

```json
[
  {"t": 0.0, "spawn": "grunt", "count": 6, "spacing": 0.4, "lane": "center"},
  {"t": 8.0, "spawn": "runner", "count": 10, "spacing": 0.2, "lane": "left"},
  {"t": 20.0, "boss": "ogre_king", "lane": "center"}
]
```

**Event Example**

```python
{
 "topic": "wave.spawn.v1",
 "version": "1.0.0",
 "timestamp": now_ms,
 "seed": seed,
 "data": {"type": "grunt", "lane": "center", "spawn_id": "S123"}
}
```

**Acceptance:**
Spawn events emitted at expected ticks (±1 frame).

---

## 🗺️ Priority 2 — Map & Lanes

### TICKET-KR-002 — `src/td_engine/map.py`

**Goal:** Define multiple paths (lanes) and tower pads.

**Implementation**

* `Map.load(path)` → load from JSON
* Expose:

  * `paths: dict[str, Path]`
  * `pads: list[BuildPad]`
* `Map.get_path(lane_name)`

**Map JSON Example**

```json
{
  "name": "map1",
  "lanes": {
    "center": {"waypoints": [[0, 600], [400, 300], [800, 0]]},
    "left": {"waypoints": [[0, 500], [300, 200], [800, 0]]}
  },
  "pads": [
    {"id": "padA", "pos": [100, 250], "allowed": ["archer", "cannon"]}
  ]
}
```

**Tests**
`tests/test_map.py` — verify lane lookup and pad occupancy rules.

**Acceptance:**
Map loads and exposes lanes/pads correctly.

---

## ❤️ Priority 3 — Lives / Leak System

### TICKET-KR-003 — Modify `enemy.py` & `world.py`

**Goal:** Lose lives when enemies reach end of path.

**Implementation**

* `GameModel.lives` (default 20)
* When `Enemy.reached_end()`:

  * Call `world.on_enemy_leaked(enemy)`
  * Decrement `lives`
  * Emit `enemy.leaked.v1`
  * If `lives <= 0`: emit `game.over.v1`

**Event Example**

```python
{
 "topic": "enemy.leaked.v1",
 "version": "1.0.0",
 "timestamp": ...,
 "seed": seed,
 "data": {"enemy_id": "E1", "type": "grunt", "lane": "center", "lives_left": 9}
}
```

**Tests**
`tests/test_leaks.py` — simulate leak, assert event emitted.

**Acceptance:**
Lives decrease, event emitted, game ends at zero lives.

---

## 🏗️ Priority 4 — Shop & Build Pads

### TICKET-KR-004 — `src/td_engine/shop.py`

**Goal:** Build, upgrade, and sell towers via commands.

**Implementation**

* `BuildPad`: id, pos, allowed_types, occupied flag
* Commands:

  * `BuildTowerCommand`
  * `UpgradeTowerCommand`
  * `SellTowerCommand`
* `GameModel.execute_command(cmd)`

**Tests**
`tests/test_shop.py` — build, upgrade, sell scenarios.

**Acceptance:**
Gold adjusts correctly, towers placed/removed, invalid commands raise error.

---

## 🪄 Priority 5 — Tower Upgrade Trees

### TICKET-KR-005 — `src/td_engine/upgrades.py`

**Goal:** Load upgrade trees from data, apply deltas.

**Tower JSON**

```json
{
 "id": "archer",
 "cost": 100,
 "stats": {"range": 120, "damage": 12, "fire_rate": 1},
 "upgrades": [
   {"id": "archer_barrage", "cost": 120, "deltas": {"fire_rate": 0.5}},
   {"id": "archer_sharp", "cost": 150, "deltas": {"damage": 8}, "prereq": "archer_barrage"}
 ]
}
```

**Tests**
`tests/test_upgrades.py` — verify stats and prerequisites.

**Acceptance:**
Upgrades modify tower and respect prerequisites.

---

## 🦸 Priority 6 — Hero System

### TICKET-KR-006 — `src/td_engine/hero.py`

**Goal:** Add a controllable hero with XP, levels, and abilities.

**Implementation**

* `Hero` class implements `IUpdatable`, `ITargetable`
* Fields: pos, hp, xp, level, abilities[]
* Methods:

  * `gain_xp()`
  * `activate_ability()`
  * `update(dt)`
* Hero controlled by player in demo

**Tests**
`tests/test_hero.py` — XP gain, level-up, cooldown enforcement.

**Acceptance:**
Hero gains XP, abilities work, cooldowns enforced.

---

## ☄️ Priority 7 — Spells & Abilities

### TICKET-KR-007 — `src/td_engine/abilities.py`

**Goal:** Global player abilities (spells).

**Implementation**

* `Ability` interface: `activate(world, origin, **kwargs)`
* Example spells:

  * `MeteorStrike`
  * `ArrowVolley`
* Emit `spell.cast.v1` event on cast.

**Event Example**

```python
{
 "topic": "spell.cast.v1",
 "version": "1.0.0",
 "timestamp": ...,
 "seed": seed,
 "data": {"spell": "meteor", "origin": {"x": 400, "y": 200}}
}
```

**Tests**
`tests/test_abilities.py` — ensure spell hits enemies and emits event.

**Acceptance:**
Spells deterministic; damage & cooldowns verified.

---

## ⚖️ Priority 8 — Wave Composer & Balance Tool

### TICKET-KR-008 — `tools/wave_builder.py`

**Goal:** CLI tool to generate wave JSON from budget and difficulty.

**Implementation**

* CLI: `python tools/wave_builder.py --budget 100 --difficulty 1.2 --seed 42`
* Output: wave JSON file

**Tests**
`tests/test_wave_builder.py` — deterministic output for same seed.

**Acceptance:**
Generated waves respect budget and reproducibility.

---

## 🕹️ Priority 9 — Arcade Demo (Playable)

### TICKET-KR-009 — `src/td_engine/demo/kingdom_rush.py`

**Goal:** Playable level using all systems.

**Implementation**

* Loads map + wave JSON
* Runs GameModel + WaveScheduler
* Simple HUD (lives, gold, wave)
* Click build pads to open shop
* Hero + one spell usable
* CLI flags:

  ```bash
  python -m td_engine.demo.kingdom_rush --level=data/waves/level1.json --seed=42
  ```

**Acceptance:**
Game runs manually without crash; player can build towers, waves spawn, enemies leak correctly.

---

## 🧪 Priority 10 — Integration & Performance Tests

### TICKET-KR-010 — `tests/test_kingdom_rush_integration.py`

**Goal:** Full simulation & performance check.

**Implementation**

* Scripted builds and wave progression
* Deterministic results
* Benchmark: 1000 enemies / 100 towers update time

**Acceptance:**
Integration passes; update loop < 16 ms / frame in benchmark.

---

## 📦 Data & File Formats

### Wave JSON

See [Priority 1 — Wave Scheduler](#-priority-1--wave-scheduler)

### Map JSON

See [Priority 2 — Map & Lanes](#-priority-2--map--lanes)

### Tower JSON

See [Priority 5 — Tower Upgrade Trees](#-priority-5--tower-upgrade-trees)

---

## 🧭 Event Topics

| Topic               | Description                |
| :------------------ | :------------------------- |
| `wave.spawn.v1`     | Scheduler triggered spawn  |
| `enemy.spawn.v1`    | Enemy created              |
| `enemy.died.v1`     | Enemy defeated             |
| `enemy.leaked.v1`   | Enemy reached end          |
| `tower.built.v1`    | Tower built                |
| `tower.upgraded.v1` | Tower upgraded             |
| `spell.cast.v1`     | Player spell used          |
| `game.over.v1`      | Game ended (reason, score) |

All payloads must include: `topic`, `version`, `timestamp`, `seed`, `data`.

---

## 🧠 Coding Rules

* Each class = one responsibility
* Composition > inheritance
* All randomness seeded
* No direct cross-module imports for UI → Model
* EventBus handles cross-system communication
* Every PR:

  * Implements one ticket
  * Adds/updates tests
  * Updates CHANGELOG
  * Passes CI

---

## 🧰 Example: Wave Scheduler Skeleton

```python
# waves.py
class WaveScheduler:
    def __init__(self, schedule, rng):
        self.events = parse(schedule)
        self.rng = rng
        self.next_index = 0
        self.elapsed = 0.0

    def update(self, dt, on_spawn):
        self.elapsed += dt
        while self.next_index < len(self.events) and self.events[self.next_index].t <= self.elapsed:
            ev = self.events[self.next_index]
            on_spawn(ev.to_spawn_payload(self.rng))
            self.next_index += 1
```

---

## ✅ Deliverable Checklist for Each PR

| Requirement | Description                      |
| :---------- | :------------------------------- |
| Code files  | Implemented per ticket           |
| Unit tests  | `pytest` verified                |
| Fixtures    | JSON data if needed              |
| Docs        | Updated README or ticket section |
| CHANGELOG   | One-line summary                 |
| CI          | Passing tests                    |

---

## 🚀 Recommended Order for the Agent

1. **KR-001** — Wave Scheduler
2. **KR-002** — Map & Lanes
3. **KR-003** — Lives / Leak
4. **KR-004** — Shop & Pads
5. **KR-005** — Tower Upgrades
6. **KR-006** — Hero System
7. **KR-007** — Spells & Abilities
8. **KR-008** — Wave Composer
9. **KR-009** — Arcade Demo
10. **KR-010** — Integration Tests

---

## 🧭 Example Run Commands

```bash
# Install dev dependencies
python -m pip install -e .[dev]

# Run all tests
pytest -q

# Run playable demo (if Arcade and assets available)
python -m td_engine.demo.kingdom_rush --level=data/waves/level1.json --seed=42
```

---

## 🏁 Acceptance Summary

✅ Deterministic, SOLID-compliant engine
✅ Multi-lane maps and waves
✅ Towers, upgrades, hero, and spells
✅ Wallet, lives, and leak mechanics
✅ Headless test coverage
✅ Playable demo showcasing full gameplay loop

---

If you want I can also:

* create `INSTRUCTIONS_KINGDOM_RUSH.md` as a file in your repo (provide patch),
* or generate the first ticket implementation (`KR-001` WaveScheduler) with tests and fixtures.

Which would you like me to do next?
