#!/usr/bin/env python3
"""
Protocol (interface) defining what the rules engine expects from state layer.

This is the "interface" in golang terms - it defines the contract that any
game state implementation must fulfill for the rules engine to work.

The rules engine should ONLY depend on this protocol, never on the concrete
GraphGameState implementation. This prevents circular dependencies and makes
the rules engine testable with mock states.
"""

from typing import Protocol, List, Optional, Set, Dict


class GameStateProtocol(Protocol):
    """
    Minimum interface that rules engine expects from state layer.

    This protocol defines ONLY the methods that rules engine actually uses.
    State layer can have additional methods for other purposes (serialization, etc.)
    but rules engine doesn't care about those.

    Think of this as the "State API" from the rules engine's perspective.
    """

    # ========== Graph Access ==========
    # Rules engine sometimes needs direct graph access for edge manipulation
    # This is a pragmatic compromise - ideally we'd have full edge primitives

    @property
    def G(self): ...  # NetworkX graph

    # ========== Turn/Phase Queries ==========

    def get_turn(self) -> int:
        """Get current turn number."""
        ...

    def get_active_player(self) -> str:
        """Get active player ID (e.g., 'p1' or 'p2')."""
        ...

    def get_phase(self) -> str:
        """Get current phase (e.g., 'main')."""
        ...

    # ========== Player Resource Queries ==========

    def get_player_lore(self, player_id: str) -> int:
        """Get player's lore count."""
        ...

    def get_player_ink_available(self, player_id: str) -> int:
        """Get player's available ink this turn."""
        ...

    def get_player_ink_total(self, player_id: str) -> int:
        """Get player's total ink pool."""
        ...

    def get_player_drops_available(self, player_id: str) -> int:
        """Get player's available ink drops this turn."""
        ...

    # ========== Card Location Queries ==========

    def get_cards_in_zone(self, player_id: str, zone_name: str) -> List[str]:
        """
        Get all card names in a zone.

        Returns list of card names (not node IDs).
        """
        ...

    def get_cards_in_play(self, player_id: Optional[str] = None) -> List[str]:
        """
        Get all cards in play (instance IDs).

        If player_id specified, only return that player's cards.
        """
        ...

    def get_card_state(self, instance_id: str) -> dict:
        """Get all properties of a card in play (owner, exerted, damage, etc.)."""
        ...

    # ========== Bag/Trigger Queries ==========

    def get_bag_triggers(self) -> List[dict]:
        """
        Get all triggered abilities in bag.

        Returns list of dicts with {ability, player, source}.
        """
        ...

    def find_card_by_name(self, card_name: str, owner: Optional[str] = None) -> Optional[str]:
        """
        Find instance ID of a card in play by name.

        Used to resolve card name → instance ID for quest/challenge.
        """
        ...

    # ========== Effect Queries ==========

    def get_modifications_for_card(self, instance_id: str) -> dict:
        """
        Get all active modifications affecting a card.

        Returns dict with keys: keywords, strength, willpower, lore, challenger, resist, etc.
        """
        ...

    # ========== Turn/Phase Mutations ==========

    def set_active_player(self, player_id: str) -> None:
        """Update active player."""
        ...

    def set_turn(self, turn_number: int) -> None:
        """Update turn number."""
        ...

    def set_phase(self, phase: str) -> None:
        """Update phase."""
        ...

    # ========== Resource Mutations ==========

    def add_lore(self, player_id: str, amount: int) -> None:
        """Add lore to player."""
        ...

    def spend_ink(self, player_id: str, amount: int) -> bool:
        """
        Spend ink for player.

        Returns True if successful, False if not enough ink.
        """
        ...

    def add_ink(self, player_id: str, amount: int = 1, exerted: bool = False) -> None:
        """Add ink to player's pool."""
        ...

    def refill_ink(self, player_id: str) -> None:
        """Refill available ink to total."""
        ...

    def use_drop(self, player_id: str) -> bool:
        """Use a drop. Returns True if successful."""
        ...

    def refill_drops(self, player_id: str, amount: int = 1) -> None:
        """Refill drops."""
        ...

    # ========== Zone Mutations ==========

    def remove_card_from_zone(self, player_id: str, zone_name: str, card_name: str) -> tuple[bool, Optional[str]]:
        """
        Remove a card from a zone (used when playing/inking).

        Returns (success, instance_id) tuple. instance_id is None if card had no instance tracking.
        """
        ...

    def add_card_to_zone(self, player_id: str, zone_name: str, card_name: str, instance_id: Optional[str] = None) -> None:
        """
        Add a card to a zone (used for draw, discard, bounce).

        Args:
            player_id: Player who owns the card
            zone_name: Zone to add card to (hand, deck, discard, etc.)
            card_name: Name of the card
            instance_id: Optional unique instance ID to track card across zones
        """
        ...

    def move_card_between_zones(self, card_name: str, from_player: str, from_zone: str,
                               to_player: str, to_zone: str) -> bool:
        """
        Move a card from one zone to another.

        Returns True if successful.
        """
        ...

    # ========== Board Mutations ==========

    def play_card_to_board(self, instance_id: str, card_name: str, player_id: str,
                          card_type: str, entered_turn: int, cost: int) -> str:
        """
        Add a card to play zone as character or item.

        Returns instance_id.
        """
        ...

    def remove_card_from_play(self, instance_id: str) -> None:
        """Remove a card from play (banished)."""
        ...

    # ========== Card State Mutations ==========

    def exert_card(self, instance_id: str) -> None:
        """Exert a card."""
        ...

    def ready_card(self, instance_id: str) -> None:
        """Ready a card (unless prevented by cant_ready effect)."""
        ...

    def ready_all_cards(self, player_id: str) -> None:
        """Ready all cards owned by player (unless prevented by effects)."""
        ...

    def damage_card(self, instance_id: str, amount: int) -> None:
        """Deal damage to a card (applies Resist reduction)."""
        ...

    # ========== Bag Mutations ==========

    def add_trigger_to_bag(self, ability: str, player_id: str, source_id: str) -> None:
        """Add a triggered ability to the bag."""
        ...

    def remove_trigger_from_bag(self, ability_name: str) -> Optional[dict]:
        """
        Remove and return a trigger from bag by ability name.

        Returns dict with {ability, player, source} or None.
        """
        ...

    # ========== Effect Mutations ==========

    def create_static_effect(self, effect_name: str, source_id: str, modifications: dict,
                           targets: Optional[List[str]] = None, expires: str = "end_of_turn",
                           target_selector: Optional[str] = None, condition: Optional[str] = None) -> str:
        """
        Create a static effect that modifies card(s).

        Returns effect node ID.
        """
        ...

    def cleanup_expired_effects(self, expire_type: str = "end_of_turn") -> None:
        """Remove effects that have expired."""
        ...

    def sync_conditional_static_effects(self, instance_id: str) -> None:
        """Sync WHILE_UNDAMAGED effects based on current damage state."""
        ...

    def activate_conditional_static_abilities(self, active_player: str) -> None:
        """Create effects for static abilities with turn-based conditions."""
        ...

    # ========== ID Generation ==========

    def get_next_instance_id(self, card_name: str, line_number: Optional[int] = None) -> str:
        """Generate next unique instance ID for a card."""
        ...

    # ========== Action Edge Management ==========

    def clear_action_edges(self) -> None:
        """Remove all action edges from the graph."""
        ...

    def add_action_edge(self, from_node: str, to_node: str, edge_type: str, action_line: str = None) -> None:
        """
        Add an action edge to the graph (primitive for rules engine).

        Args:
            from_node: Source node ID
            to_node: Target node ID
            edge_type: Type of action edge (can_quest, can_challenge, etc.)
            action_line: Optional action line DSL string
        """
        ...
