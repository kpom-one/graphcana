#!/usr/bin/env python3
"""
Action edge primitives for GraphGameState.

DEPRECATED: Action edge orchestration has moved to rules_engine/action_space.py

This module now only contains low-level primitives for checking and clearing
action edges. All orchestration logic (deciding what edges to add) is now
in the rules engine where it belongs.
"""


class ActionEdgeManager:
    """
    Low-level action edge primitives for the game state graph.

    This class only provides primitives for checking/clearing edges.
    The rules engine (rules_engine/action_space.py) is responsible for
    orchestrating which edges to add.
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

    # ========== Action Edge Primitives ==========

    def has_action_edge(self, from_node: str, to_node: str, action_type: str) -> bool:
        """
        Check if a specific action edge exists in the graph.

        Args:
            from_node: Source node ID
            to_node: Target node ID
            action_type: Type of action edge (can_quest, can_challenge, etc.)

        Returns:
            bool: True if edge exists with correct type
        """
        if not self.G.has_edge(from_node, to_node):
            return False

        # MultiDiGraph returns a dict of edges keyed by edge key
        edge_dict = self.G.get_edge_data(from_node, to_node)

        # Check if any of the edges has the correct type
        for edge_key, edge_data in edge_dict.items():
            if edge_data.get('type') == action_type:
                return True

        return False

    def clear_action_edges(self):
        """
        Remove all action edges from the graph.

        Action edges are ephemeral and represent the current legal action space.
        This should be called when ending a turn or when actions are no longer valid.
        """
        action_edge_types = ['can_quest', 'can_challenge', 'can_play', 'can_ink', 'can_sing', 'can_target', 'can_decline', 'can_accept', 'can_pass', 'can_start_turn']
        edges_to_remove = [
            (u, v) for u, v, d in self.G.edges(data=True)
            if d.get('type') in action_edge_types
        ]
        self.G.remove_edges_from(edges_to_remove)
