"""
Log parser orchestrator.

Handles initialization, replaying log lines, and formatting output.
"""

import sys

# Import constants and graph-native state
from constants import Zone
from game_state import GraphGameState

# Import rules engine
from rules_engine.queries import get_opponent
from rules_engine import action_space

# Import action parsers
from .parsers import (
    parse_ink_action,
    parse_play_action,
    parse_quest_action,
    parse_challenge_action,
    parse_sing_action,
    parse_bag_action,
)


def initialize_game_state(decklists=None, seed=None):
    """Create initial game state with standard Lorcana rules.

    Args:
        decklists: Optional dict of {player_id: [card_names]} for decklists
        seed: Optional random seed for deterministic deck shuffling

    Returns:
        GraphGameState: Graph-native game state
    """
    state = GraphGameState()
    state.initialize_from_config(decklists, seed=seed)
    return state


def ready_all_cards(state, player_id):
    """Ready all cards for a player at start of turn."""
    state.ready_all_cards(player_id)


def _add_start_turn_edge(state):
    """
    Add start turn edge after pass.

    Points from current active player to turn node, allowing the player to
    start the next turn. In the future, this can check for start-of-turn
    triggers and add conditional edges.

    Args:
        state: Current game state
    """
    current_player = state.get_active_player()
    if not current_player:
        return

    current_turn = state.get_turn()
    next_turn = current_turn + 1

    # Action line format: reuse existing s:t{N} format
    action_line = f"s:t{next_turn}"

    state.add_action_edge(
        current_player,       # Player who just passed
        "turn",              # Turn node
        "can_start_turn",    # Edge type
        action_line          # s:t{next_turn}
    )


def start_turn(state, turn_num):
    """Start a new turn with the given number."""
    # Update turn and active player FIRST (needed for turn-based effect expiration)
    state.set_turn(turn_num)
    active_player = "p1" if turn_num % 2 == 1 else "p2"
    state.set_active_player(active_player)

    # Cleanup: Remove effects that expired at end of previous player's turn
    # This happens AFTER setting turn so "end_of_next_turn" effects can check current turn
    if turn_num > 1:
        state.cleanup_expired_effects(expire_type="end_of_turn")

    # Start of turn: ready all cards, refresh ink, gain drop
    ready_all_cards(state, active_player)
    state.refill_ink(active_player)

    # Gain 1 drop at start of turn
    state.refill_drops(active_player, amount=1)

    # Draw a card (after turn 1)
    if turn_num > 1:
        from rules_engine.abilities.common import draw_card
        draw_card(state, active_player, num=1)

    # Activate static abilities that are conditional on turn phase
    state.activate_conditional_static_abilities(active_player)

    # Update action edges after start of turn
    action_space.update_action_edges(state)

    return state


def parse_start_turn_action(state, active_player, rest, line_number=None):
    """Parse start turn action: s:t<number>

    Args:
        state: Game state
        active_player: Current active player (ignored, turn determines this)
        rest: Just the turn number after "s:t" prefix is stripped
        line_number: Line number in log

    Returns:
        bool: Success/failure
    """
    # rest is just the number (e.g., "1" from "s:t1")
    try:
        turn_num = int(rest)
        start_turn(state, turn_num)
        return True
    except (ValueError, IndexError):
        print(f"\n{'=' * 60}", file=sys.stderr)
        print(f"ERROR: Invalid start turn format: s:t{rest}", file=sys.stderr)
        print(f"Expected: s:t<number> (e.g., s:t1, s:t2)", file=sys.stderr)
        print(f"{'=' * 60}\n", file=sys.stderr)
        return False


def parse_pass_action(state, active_player, rest, line_number=None):
    """Parse pass action (end turn)

    Args:
        state: Game state
        active_player: Current active player
        rest: Empty string (pass has no args)
        line_number: Line number in log

    Returns:
        bool: Success/failure
    """
    # Check if bag has pending triggers
    bag = state.get_bag_triggers()
    if bag:
        print(f"\n{'=' * 60}", file=sys.stderr)
        print(f"ERROR: Cannot pass - bag has pending triggers", file=sys.stderr)
        print(f"Pending abilities: {[t['ability'] for t in bag]}", file=sys.stderr)
        print(f"Use: b:<ability-name> [param:value]", file=sys.stderr)
        print(f" or: b:<ability-name> decline (if optional)", file=sys.stderr)
        print(f"{'=' * 60}\n", file=sys.stderr)
        return False

    # Clear all action edges when passing (end of turn)
    state.clear_action_edges()

    # Add start turn edge for next turn
    _add_start_turn_edge(state)

    return True


# Action parser registry
# NOTE: Order matters! Check s:t before s: to handle start turn vs sing
ACTION_PARSERS = {
    "i:": parse_ink_action,
    "p:": parse_play_action,
    "q:": parse_quest_action,
    "c:": parse_challenge_action,
    "s:t": parse_start_turn_action,  # Start turn (must come before s:)
    "s:": parse_sing_action,          # Sing (general s:)
    "b:": parse_bag_action,
    "pass": parse_pass_action,        # Pass (end turn)
}


def parse_action(action_str, state, active_player, line_number=None):
    """Parse and apply a single action using action parser registry.

    Args:
        action_str: The action string to parse
        state: Game state
        active_player: Current active player
        line_number: Line number in the log (used for instance IDs)

    Returns:
        bool: Success/failure
    """

    # Simple bag blocking check: if bag has triggers, ONLY b: actions allowed
    bag = state.get_bag_triggers()
    if bag and not action_str.startswith("b:"):
        print(f"\n{'=' * 60}", file=sys.stderr)
        print(
            f"ERROR: Bag has pending triggers - must resolve before other actions",
            file=sys.stderr,
        )
        print(f"Action attempted: {action_str}", file=sys.stderr)
        print(f"Pending abilities: {[t['ability'] for t in bag]}", file=sys.stderr)
        print(f"Use: b:<ability-name> [param:value]", file=sys.stderr)
        print(f" or: b:<ability-name> decline (if optional)", file=sys.stderr)
        print(f"{'=' * 60}\n", file=sys.stderr)
        return False

    # Find matching parser from registry
    for prefix, parser_func in ACTION_PARSERS.items():
        if action_str.startswith(prefix):
            rest = action_str[len(prefix):]
            success = parser_func(state, active_player, rest, line_number)

            # After action completes (success or failure), recompute action edges
            # This ensures edges reflect all state changes from the action
            if success:
                action_space.update_action_edges(state)

            return success

    # No matching parser found
    print(f"\n{'=' * 60}", file=sys.stderr)
    print(f"ERROR: Unknown action format: {action_str}", file=sys.stderr)
    print(f"{'=' * 60}\n", file=sys.stderr)
    return False


def format_state_for_output(state):
    """Format state for JSON output (graph format with nodes + edges)."""
    # Graph-native: just serialize the graph
    return state.to_dict()


def replay_log_lines(state, log_lines):
    """
    Process log lines and update game state.

    Args:
        state: Initialized game state
        log_lines: List of log line strings to process

    Returns:
        state: Updated game state
    """
    for line_idx, line in enumerate(log_lines, start=1):
        line = line.strip()

        # Skip empty lines and comments
        if not line or line.startswith('#'):
            continue

        # All actions now handled uniformly through parse_action
        active_player = state.get_active_player()
        parse_action(line, state, active_player, line_idx)

    return state


