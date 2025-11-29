"""Tests for hero system with XP, levels, and abilities."""

import pytest
from td_engine.core import Vec2
from td_engine.hero import Hero, HeroAbility, create_hero_from_dict


def test_hero_init():
    """Test hero initialization."""
    hero = Hero(
        pos=Vec2(100, 200),
        hp=150,
        max_hp=200,
        speed=80.0
    )
    
    assert hero.pos == Vec2(100, 200)
    assert hero.hp == 150
    assert hero.max_hp == 200
    assert hero.speed == 80.0
    assert hero.level == 1
    assert hero.xp == 0
    assert hero.xp_for_next_level == 100
    assert not hero.is_dead
    assert len(hero.abilities) == 0


def test_hero_with_abilities():
    """Test hero initialization with abilities."""
    abilities = [
        HeroAbility(id="strike", name="Strike", cooldown=5.0),
        HeroAbility(id="heal", name="Heal", cooldown=10.0)
    ]
    
    hero = Hero(
        pos=Vec2(0, 0),
        hp=100,
        max_hp=100,
        abilities=abilities
    )
    
    assert len(hero.abilities) == 2
    assert hero.get_ability("strike") is not None
    assert hero.get_ability("heal") is not None
    assert hero.get_ability("unknown") is None


def test_hero_damage():
    """Test hero taking damage."""
    hero = Hero(pos=Vec2(0, 0), hp=100, max_hp=100)
    
    hero.apply_damage(30)
    assert hero.hp == 70
    assert not hero.is_dead
    
    hero.apply_damage(70)
    assert hero.hp == 0
    assert hero.is_dead


def test_hero_heal():
    """Test hero healing."""
    hero = Hero(pos=Vec2(0, 0), hp=50, max_hp=100)
    
    hero.heal(30)
    assert hero.hp == 80
    
    # Cannot overheal
    hero.heal(50)
    assert hero.hp == 100


def test_hero_gain_xp():
    """Test gaining XP."""
    hero = Hero(pos=Vec2(0, 0), hp=100, max_hp=100)
    
    # Gain XP without leveling
    leveled_up = hero.gain_xp(50)
    assert not leveled_up
    assert hero.xp == 50
    assert hero.level == 1
    
    # Gain more XP to level up
    leveled_up = hero.gain_xp(50)
    assert leveled_up
    assert hero.level == 2
    assert hero.xp == 0  # XP resets
    assert hero.xp_for_next_level == 150  # Increased requirement


def test_hero_multiple_level_ups():
    """Test multiple level ups."""
    hero = Hero(pos=Vec2(0, 0), hp=100, max_hp=100)
    
    # Level 1 -> 2 (need 100 XP)
    hero.gain_xp(100)
    assert hero.level == 2
    assert hero.xp_for_next_level == 150
    
    # Level 2 -> 3 (need 150 XP)
    hero.gain_xp(150)
    assert hero.level == 3
    assert hero.xp_for_next_level == 225
    
    # Level 3 -> 4 (need 225 XP)
    hero.gain_xp(225)
    assert hero.level == 4


def test_hero_level_up_heals():
    """Test that leveling up heals hero to full."""
    hero = Hero(pos=Vec2(0, 0), hp=50, max_hp=100)
    
    hero.gain_xp(100)
    assert hero.level == 2
    assert hero.hp == 100  # Healed to full


def test_hero_xp_progress():
    """Test XP progress calculation."""
    hero = Hero(pos=Vec2(0, 0), hp=100, max_hp=100)
    
    # 0% progress
    assert hero.get_xp_progress() == 0.0
    
    # 50% progress
    hero.gain_xp(50)
    assert hero.get_xp_progress() == 0.5
    
    # 100% progress (level up)
    hero.gain_xp(50)
    assert hero.level == 2
    assert hero.get_xp_progress() == 0.0  # Reset


def test_hero_movement():
    """Test hero movement."""
    hero = Hero(pos=Vec2(0, 0), hp=100, max_hp=100, speed=100.0)
    
    # Set target
    hero.move_to(Vec2(100, 0))
    assert hero.target_pos == Vec2(100, 0)
    
    # Update for 0.5 seconds (should move 50 units)
    hero.update(0.5)
    assert abs(hero.pos.x - 50) < 1
    assert abs(hero.pos.y - 0) < 1
    
    # Update for another 0.6 seconds (should reach target)
    hero.update(0.6)
    assert abs(hero.pos.x - 100) < 1
    assert abs(hero.pos.y - 0) < 1
    assert hero.target_pos is None  # Target cleared


def test_hero_movement_diagonal():
    """Test hero movement in diagonal direction."""
    hero = Hero(pos=Vec2(0, 0), hp=100, max_hp=100, speed=100.0)
    
    # Move diagonally
    hero.move_to(Vec2(100, 100))
    hero.update(1.0)
    
    # Should move 100 units towards target (not 100 in each axis)
    distance_moved = ((hero.pos.x ** 2 + hero.pos.y ** 2) ** 0.5)
    assert abs(distance_moved - 100) < 1


def test_hero_stop():
    """Test stopping hero movement."""
    hero = Hero(pos=Vec2(0, 0), hp=100, max_hp=100, speed=100.0)
    
    hero.move_to(Vec2(100, 0))
    hero.update(0.1)
    
    # Stop movement
    hero.stop()
    assert hero.target_pos is None
    assert hero.velocity == Vec2(0, 0)
    
    # Position should not change
    pos_before = hero.pos
    hero.update(0.1)
    assert hero.pos == pos_before


def test_ability_cooldown():
    """Test ability cooldown system."""
    ability = HeroAbility(id="strike", name="Strike", cooldown=5.0)
    
    assert ability.is_ready()
    
    # Use ability
    success = ability.use()
    assert success
    assert not ability.is_ready()
    
    # Cannot use while on cooldown
    success = ability.use()
    assert not success
    
    # Update cooldown
    ability.update(3.0)
    assert not ability.is_ready()
    
    ability.update(2.0)
    assert ability.is_ready()


def test_hero_activate_ability():
    """Test activating hero abilities."""
    ability = HeroAbility(id="strike", name="Strike", cooldown=5.0)
    hero = Hero(
        pos=Vec2(0, 0),
        hp=100,
        max_hp=100,
        abilities=[ability]
    )
    
    # Activate ability
    success = hero.activate_ability("strike")
    assert success
    assert not ability.is_ready()
    
    # Cannot activate while on cooldown
    success = hero.activate_ability("strike")
    assert not success
    
    # Update hero (should update abilities)
    hero.update(5.0)
    assert ability.is_ready()
    
    # Can activate again
    success = hero.activate_ability("strike")
    assert success


def test_hero_activate_unknown_ability():
    """Test activating unknown ability."""
    hero = Hero(pos=Vec2(0, 0), hp=100, max_hp=100)
    
    success = hero.activate_ability("unknown")
    assert not success


def test_hero_dead_no_update():
    """Test that dead hero doesn't update."""
    ability = HeroAbility(id="strike", name="Strike", cooldown=5.0)
    hero = Hero(
        pos=Vec2(0, 0),
        hp=10,
        max_hp=100,
        abilities=[ability]
    )
    
    # Use ability then die
    hero.activate_ability("strike")
    hero.apply_damage(10)
    assert hero.is_dead
    
    # Update should not affect abilities or movement
    hero.move_to(Vec2(100, 0))
    hero.update(10.0)
    
    assert hero.pos == Vec2(0, 0)  # Didn't move
    assert not ability.is_ready()  # Cooldown didn't update


def test_create_hero_from_dict():
    """Test creating hero from dictionary."""
    data = {
        "pos": [100, 200],
        "hp": 150,
        "max_hp": 200,
        "speed": 80.0,
        "abilities": [
            {"id": "strike", "name": "Mighty Strike", "cooldown": 5.0},
            {"id": "heal", "name": "Healing Touch", "cooldown": 10.0, "mana_cost": 20}
        ]
    }
    
    hero = create_hero_from_dict(data)
    
    assert hero.pos == Vec2(100, 200)
    assert hero.hp == 150
    assert hero.max_hp == 200
    assert hero.speed == 80.0
    assert len(hero.abilities) == 2
    
    strike = hero.get_ability("strike")
    assert strike is not None
    assert strike.name == "Mighty Strike"
    assert strike.cooldown == 5.0
    
    heal = hero.get_ability("heal")
    assert heal is not None
    assert heal.mana_cost == 20


def test_create_hero_from_dict_minimal():
    """Test creating hero from minimal dictionary."""
    data = {
        "pos": [0, 0],
        "hp": 100,
        "max_hp": 100
    }
    
    hero = create_hero_from_dict(data)
    
    assert hero.pos == Vec2(0, 0)
    assert hero.speed == 100.0  # Default
    assert len(hero.abilities) == 0


def test_hero_implements_protocols():
    """Test that Hero implements required protocols."""
    hero = Hero(pos=Vec2(0, 0), hp=100, max_hp=100)
    
    # IUpdatable
    assert hasattr(hero, "update")
    assert callable(hero.update)
    
    # ITargetable
    assert hasattr(hero, "pos")
    assert hasattr(hero, "apply_damage")
    assert callable(hero.apply_damage)
