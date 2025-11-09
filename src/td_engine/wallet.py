"""Wallet for tracking player gold."""

from td_engine.events import EventBus


class Wallet:
    """
    Tracks player gold, subscribes to enemy death events.
    
    Demonstrates event-driven design: no direct dependency on Enemy.
    """

    def __init__(self, bus: EventBus, gold_per_kill: float = 10.0) -> None:
        """
        Initialize wallet and subscribe to enemy deaths.
        
        Args:
            bus: Event bus to subscribe to
            gold_per_kill: Gold awarded per enemy killed
        """
        self.gold = 0.0
        self.gold_per_kill = gold_per_kill
        bus.on("enemy.died", self._on_enemy_died)

    def _on_enemy_died(self, enemy) -> None:
        """
        Handle enemy death event.
        
        Args:
            enemy: The enemy that died
        """
        self.gold += self.gold_per_kill
