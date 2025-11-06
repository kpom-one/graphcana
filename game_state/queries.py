#!/usr/bin/env python3
"""
Read-only query methods for GraphGameState.

All methods in this module are pure reads - no graph mutations.
"""

from typing import List, Optional, Set
from constants import Zone, NodeType


class GraphQueries:
    """
    Read-only queries for the game state graph.

    This class provides all getter methods without any state mutations.
    """

    def __init__(self, state):
        """
        Initialize with reference to parent GraphGameState.

        Args:
            state: GraphGameState instance (for accessing self.G)
        """
        self.state = state

    @property
    def G(self):
        """Convenience property to access the graph."""
        return self.state.G

    # ========== Turn/Phase Queries ==========

    def get_turn(self) -> int:
        """Get current turn number."""
        return self.G.nodes["turn"]["number"]

    def get_active_player(self) -> str:
        """Get active player ID."""
        return self.G.nodes["turn"]["active_player"]

    def get_phase(self) -> str:
        """Get current phase."""
        return self.G.nodes["turn"]["phase"]

    # ========== Player Resource Queries ==========

    def get_player_lore(self, player_id: str) -> int:
        """Get player's lore count."""
        return self.G.nodes[player_id]["lore"]

    def get_player_ink_available(self, player_id: str) -> int:
        """Get player's available ink."""
        return self.G.nodes[player_id]["ink_available"]

    def get_player_ink_total(self, player_id: str) -> int:
        """Get player's total ink."""
        return self.G.nodes[player_id]["ink_total"]

    def get_player_drops_available(self, player_id: str) -> int:
        """Get player's available drops."""
        return self.G.nodes[player_id]["drops_available"]

    # ========== Card Location Queries ==========

    def get_cards_in_zone(self, player_id: str, zone_name: str) -> List[str]:
        """
        Get all card names in a zone.

        Returns list of card names (not node IDs).
        """
        zone_id = f"{player_id}-{zone_name}"
        if zone_id not in self.G:
            return []

        # Find all nodes with edge to this zone
        card_nodes = [
            node for node in self.G.predecessors(zone_id)
            if self.G.nodes[node].get("type") == NodeType.CARD_IN_ZONE
        ]

        # Return card names in order
        card_nodes_sorted = sorted(card_nodes, key=lambda n: self.G.nodes[n].get("position", 0))
        return [self.G.nodes[node]["card_name"] for node in card_nodes_sorted]

    def get_cards_in_play(self, player_id: Optional[str] = None) -> List[str]:
        """
        Get all cards in play (instance IDs).

        If player_id specified, only return that player's cards.
        """
        play_cards = [
            node for node in self.G.predecessors(Zone.PLAY)
            if self.G.nodes[node].get("type") in [NodeType.CHARACTER, NodeType.ITEM]
        ]

        if player_id:
            play_cards = [
                node for node in play_cards
                if self.G.nodes[node].get("owner") == player_id
            ]

        return play_cards

    def get_card_state(self, instance_id: str) -> dict:
        """Get all properties of a card in play."""
        if instance_id not in self.G:
            return {}
        return dict(self.G.nodes[instance_id])

    # ========== Bag/Trigger Queries ==========

    def get_bag_triggers(self) -> List[dict]:
        """
        Get all triggered abilities in bag.

        Returns list of dicts with {ability, player, source}.
        """
        ability_nodes = [
            node for node in self.G.nodes()
            if self.G.nodes[node].get("type") == "ability"
        ]

        return [
            {
                "ability": self.G.nodes[node]["ability"],
                "player": self.G.nodes[node]["player"],
                "source": self.G.nodes[node]["source"]
            }
            for node in ability_nodes
        ]

    def find_trigger_in_bag(self, ability_name: str) -> Optional[dict]:
        """
        Find a trigger in bag by ability name without removing it.

        Returns dict with {ability, player, source} or None.
        """
        for node in self.G.nodes():
            if (self.G.nodes[node].get("type") == "ability" and
                self.G.nodes[node].get("ability") == ability_name):
                return {
                    "ability": self.G.nodes[node]["ability"],
                    "player": self.G.nodes[node]["player"],
                    "source": self.G.nodes[node]["source"]
                }
        return None

    # ========== Card Lookup ==========

    def find_card_by_name(self, card_name: str, owner: Optional[str] = None) -> Optional[str]:
        """
        Find instance ID of a card in play by name.

        Used to resolve card name → instance ID for quest/challenge.
        Uses O(1) index lookup when owner is specified.
        """
        if owner is not None:
            # Fast path: Use index for O(1) lookup
            return self.state._cards_in_play_index.get((card_name, owner))

        # Slow path: Search all owners (rare case)
        for node in self.get_cards_in_play():
            if self.G.nodes[node].get("card_name") == card_name:
                return node
        return None

    # ========== Information Tracking ==========

    def get_revealed_cards(self, player_id: str) -> Set[str]:
        """
        Get all cards that have been revealed for a player.

        Revealed = in play, discard, inkwell, or known in hand.
        """
        revealed = set()

        # Cards in play
        for instance_id in self.get_cards_in_play(player_id):
            card_state = self.get_card_state(instance_id)
            revealed.add(card_state.get("card_name"))

        # Cards in zones (discard, inkwell)
        for zone in [Zone.DISCARD, Zone.INKWELL]:
            revealed.update(self.get_cards_in_zone(player_id, zone))

        # Known cards in hand (not placeholders)
        hand = self.get_cards_in_zone(player_id, Zone.HAND)
        for card_name in hand:
            if not card_name.startswith(f"{player_id}_hand_"):
                revealed.add(card_name)

        return revealed
