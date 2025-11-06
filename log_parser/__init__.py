"""
Log Parser Package

This package handles parsing Lorcana game logs and replaying them into game state.
It understands the log format (i:, p:, q:, etc.) and orchestrates game flow.

Key exports:
- initialize_game_state: Create initial state from config and decks
- replay_log_lines: Process log lines and update game state
- format_state_for_output: Serialize state to dict/JSON
"""

from .orchestrator import (
    initialize_game_state,
    replay_log_lines,
    format_state_for_output,
)

__all__ = [
    "initialize_game_state",
    "replay_log_lines",
    "format_state_for_output",
]
