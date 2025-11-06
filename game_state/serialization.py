#!/usr/bin/env python3
"""
Serialization methods for GraphGameState.

Handles JSON export and visualization helpers.
"""

from typing import List

from constants import Zone
from rules_engine.conditions.play import can_play_card
from rules_engine.effects.sing import get_available_singers
from rules_engine.cards.card_lookup import get_card
from constants import EdgeType


class GraphSerializer:
    """
    Serialization and export methods for the game state graph.

    Converts graph state to JSON for API consumption.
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

    # ========== Visualization Helpers ==========

    def add_possible_play_nodes(self, player_id: str, decklist: List[str]):
        """
        Add "ghost" nodes for ALL cards in decklist that would be playable.

        For visualization: shows what they could play if they had each card.
        """
        from collections import Counter

        # Get unique cards from decklist
        decklist_counts = Counter(decklist)
        unique_cards = list(decklist_counts.keys())

        # Only show for active player's turn
        active_player = self.state.queries.get_active_player()
        if active_player != player_id:
            return

        # For each card in decklist, check if it would be playable
        for card_name in unique_cards:
            card = get_card(card_name)
            if not card:
                continue

            # Check if it's playable
            can_play = can_play_card(self.state, player_id, card_name)
            can_sing = False

            # Check if it's singable
            if "Song" in card.card_type():
                singers = get_available_singers(self.state, player_id, card_name)
                can_sing = len(singers) > 0

            if can_play or can_sing:
                # Create potential play node
                node_id = f"{player_id}-potential-{card_name}"
                self.G.add_node(node_id,
                    type="potential_play",
                    card_name=card_name,
                    owner=player_id,
                    potential=True  # Flag for visualization
                )

                # Add "could_have" edge from hand zone to potential card
                # This shows it's a potential card that could be in hand
                hand_zone = f"{player_id}-hand"
                self.G.add_edge(hand_zone, node_id,
                    type=EdgeType.COULD_HAVE,
                    potential=True
                )

    # ========== JSON Export ==========

    def _make_serializable(self, obj):
        """Recursively remove non-serializable values from a dict/list."""
        if isinstance(obj, dict):
            return {k: self._make_serializable(v) for k, v in obj.items() if not callable(v)}
        elif isinstance(obj, list):
            return [self._make_serializable(item) for item in obj if not callable(item)]
        elif callable(obj):
            return None  # Skip callables
        else:
            return obj

    def to_dict(self) -> dict:
        """
        Export graph to dict format for visualization.

        Returns dict with nodes and edges keys.
        """
        import json
        nodes = {}
        for node_id in self.G.nodes():
            node_data = self._make_serializable(dict(self.G.nodes[node_id]))
            nodes[node_id] = node_data

        edges = []
        for from_id, to_id, edge_data in self.G.edges(data=True):
            clean_edge_data = self._make_serializable(dict(edge_data))
            edges.append({
                "from": from_id,
                "to": to_id,
                **clean_edge_data
            })

        return {
            "nodes": nodes,
            "edges": edges,
            "metadata": {
                "turn": self.state.queries.get_turn(),
                "active_player": self.state.queries.get_active_player(),
                "node_count": len(nodes),
                "edge_count": len(edges)
            }
        }
