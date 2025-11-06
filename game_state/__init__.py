"""
Game State Package

This package manages the graph-native game state representation using NetworkX.
The game state is a directed graph where nodes are game entities and edges are relationships.

Key exports:
- GraphGameState: The main state container class
"""

from .graph_state import GraphGameState

__all__ = ["GraphGameState"]
