"""
Wave Builder CLI Tool

Generates balanced wave schedules from budget and difficulty parameters.
Output is deterministic based on the provided seed.

Usage:
    python tools/wave_builder.py --budget 100 --difficulty 1.2 --seed 42 --output waves.json
"""

import argparse
import json
import random
from dataclasses import dataclass
from typing import Any


@dataclass
class EnemyTemplate:
    """Template for an enemy type."""
    
    type: str
    cost: int  # Budget cost to spawn this enemy
    strength: float  # Relative strength (for difficulty scaling)
    speed_multiplier: float = 1.0


# Enemy templates database
ENEMY_TEMPLATES = {
    "grunt": EnemyTemplate(type="grunt", cost=1, strength=1.0, speed_multiplier=1.0),
    "runner": EnemyTemplate(type="runner", cost=2, strength=0.8, speed_multiplier=1.5),
    "tank": EnemyTemplate(type="tank", cost=5, strength=3.0, speed_multiplier=0.6),
    "swarm": EnemyTemplate(type="swarm", cost=1, strength=0.5, speed_multiplier=1.2),
    "elite": EnemyTemplate(type="elite", cost=8, strength=5.0, speed_multiplier=0.8),
    "boss": EnemyTemplate(type="boss", cost=20, strength=15.0, speed_multiplier=0.5),
}

LANES = ["center", "left", "right"]


def generate_wave_schedule(
    budget: int,
    difficulty: float,
    seed: int,
    min_waves: int = 3,
    max_waves: int = 10
) -> list[dict[str, Any]]:
    """
    Generate a wave schedule from budget and difficulty.
    
    Args:
        budget: Total budget for spawning enemies
        difficulty: Difficulty multiplier (1.0 = normal, 2.0 = hard)
        seed: Random seed for determinism
        min_waves: Minimum number of waves
        max_waves: Maximum number of waves
        
    Returns:
        List of spawn event dictionaries
    """
    rng = random.Random(seed)
    
    # Calculate number of waves based on budget
    # More budget = more waves, but scaled by difficulty
    base_waves = min(max_waves, max(min_waves, budget // 20))
    num_waves = max(min_waves, min(max_waves, int(base_waves * (1.0 + difficulty * 0.2))))
    
    # Distribute budget across waves (early waves get less, later waves get more)
    wave_budgets = []
    total_weight = sum(1 + i * 0.3 for i in range(num_waves))
    
    for i in range(num_waves):
        weight = 1 + i * 0.3  # Later waves get more budget
        wave_budget = int((budget * weight) / total_weight)
        wave_budgets.append(max(1, wave_budget))
    
    # Generate spawn events
    events = []
    current_time = 0.0
    
    for wave_idx, wave_budget in enumerate(wave_budgets):
        # Boss wave every 5 waves
        is_boss_wave = (wave_idx + 1) % 5 == 0
        
        if is_boss_wave and wave_budget >= ENEMY_TEMPLATES["boss"].cost:
            # Boss wave: spawn boss + some support units
            boss_cost = ENEMY_TEMPLATES["boss"].cost
            remaining = wave_budget - boss_cost
            
            # Spawn boss
            lane = rng.choice(LANES)
            events.append({
                "t": current_time,
                "spawn": "boss",
                "count": 1,
                "spacing": 0.0,
                "lane": lane
            })
            current_time += 3.0  # Wait before support
            
            # Spawn support units
            if remaining > 0:
                support_events = _generate_wave_events(
                    remaining,
                    difficulty,
                    rng,
                    current_time,
                    allow_boss=False
                )
                events.extend(support_events)
                if support_events:
                    current_time = support_events[-1]["t"] + 2.0
        else:
            # Regular wave
            wave_events = _generate_wave_events(
                wave_budget,
                difficulty,
                rng,
                current_time,
                allow_boss=False
            )
            events.extend(wave_events)
            if wave_events:
                current_time = wave_events[-1]["t"] + 5.0
        
        # Delay between waves increases with wave number
        current_time += 5.0 + wave_idx * 1.0
    
    return events


def _generate_wave_events(
    budget: int,
    difficulty: float,
    rng: random.Random,
    start_time: float,
    allow_boss: bool = False
) -> list[dict[str, Any]]:
    """Generate spawn events for a single wave."""
    events = []
    remaining_budget = budget
    current_time = start_time
    
    # Choose enemy types based on difficulty and budget
    available_types = []
    for name, template in ENEMY_TEMPLATES.items():
        if name == "boss" and not allow_boss:
            continue
        if template.cost <= remaining_budget:
            # Weight by cost (prefer cheaper enemies, but allow variety)
            weight = max(1, budget // template.cost)
            available_types.extend([name] * min(weight, 5))
    
    if not available_types:
        return events
    
    # Spawn enemies until budget exhausted
    while remaining_budget > 0 and available_types:
        enemy_type = rng.choice(available_types)
        template = ENEMY_TEMPLATES[enemy_type]
        
        if template.cost > remaining_budget:
            # Can't afford this enemy, try another
            available_types = [t for t in available_types if ENEMY_TEMPLATES[t].cost <= remaining_budget]
            if not available_types:
                break
            continue
        
        # Determine spawn count (more for cheaper enemies)
        max_count = min(remaining_budget // template.cost, 15)
        if difficulty > 1.5:
            # Higher difficulty = more enemies per spawn
            max_count = int(max_count * 1.3)
        
        count = rng.randint(1, max(1, max_count))
        
        # Choose lane
        lane = rng.choice(LANES)
        
        # Spacing between spawns (faster enemies spawn faster)
        base_spacing = 0.3 / template.speed_multiplier
        spacing = base_spacing * (1.0 / max(0.5, difficulty * 0.8))
        
        # Create spawn event
        events.append({
            "t": current_time,
            "spawn": enemy_type,
            "count": count,
            "spacing": round(spacing, 2),
            "lane": lane
        })
        
        # Update budget and time
        cost = template.cost * count
        remaining_budget -= cost
        current_time += spacing * count + rng.uniform(0.5, 2.0)
        
        # Update available types
        available_types = [
            t for t in ENEMY_TEMPLATES.keys()
            if t != "boss" or allow_boss
            if ENEMY_TEMPLATES[t].cost <= remaining_budget
        ]
    
    return events


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Generate balanced wave schedules for tower defense games"
    )
    parser.add_argument(
        "--budget",
        type=int,
        required=True,
        help="Total budget for spawning enemies (e.g., 100)"
    )
    parser.add_argument(
        "--difficulty",
        type=float,
        default=1.0,
        help="Difficulty multiplier (1.0 = normal, 2.0 = hard)"
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for deterministic generation"
    )
    parser.add_argument(
        "--output",
        type=str,
        default="waves.json",
        help="Output JSON file path"
    )
    parser.add_argument(
        "--min-waves",
        type=int,
        default=3,
        help="Minimum number of waves"
    )
    parser.add_argument(
        "--max-waves",
        type=int,
        default=10,
        help="Maximum number of waves"
    )
    
    args = parser.parse_args()
    
    # Generate wave schedule
    events = generate_wave_schedule(
        budget=args.budget,
        difficulty=args.difficulty,
        seed=args.seed,
        min_waves=args.min_waves,
        max_waves=args.max_waves
    )
    
    # Write to file
    with open(args.output, 'w') as f:
        json.dump(events, f, indent=2)
    
    # Print summary
    total_enemies = sum(e.get("count", 1) for e in events)
    duration = events[-1]["t"] if events else 0.0
    
    print(f"✅ Generated wave schedule:")
    print(f"   • Budget: {args.budget}")
    print(f"   • Difficulty: {args.difficulty}")
    print(f"   • Seed: {args.seed}")
    print(f"   • Waves: {len([e for e in events if e.get('t', 0) >= 0])}")
    print(f"   • Total enemies: {total_enemies}")
    print(f"   • Duration: {duration:.1f}s")
    print(f"   • Output: {args.output}")


if __name__ == "__main__":
    main()
