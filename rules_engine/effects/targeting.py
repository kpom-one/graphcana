"""
Targeting helpers for abilities.

Common functions for validating and extracting targets from ability parameters.
"""

import sys


def require_target(params, ability_name, state=None, require_in_play=True, silent=False):
    """
    Extract and validate a required target parameter.

    Args:
        params: Parameters dict (e.g., {"target": "instance-id"})
        ability_name: Name of ability for error messages
        state: Game state (optional, for validation)
        require_in_play: If True, validate target exists in cards_in_play
        silent: If True, don't print error messages (useful for partial resolution)

    Returns:
        str | None: Target instance ID if valid, None if missing/invalid
    """
    if not params or "target" not in params:
        if not silent:
            print(
                f"ERROR: {ability_name} requires target parameter",
                file=sys.stderr,
            )
        return None

    target_id = params["target"]

    # Optionally validate target exists in play
    if require_in_play and state:
        if not state.get_card_state(target_id):
            print(
                f"ERROR: {ability_name} target '{target_id}' not in play",
                file=sys.stderr,
            )
            return None

    return target_id


def get_optional_target(params, state=None, require_in_play=True):
    """
    Extract an optional target parameter.

    Args:
        params: Parameters dict (e.g., {"target": "instance-id"})
        state: Game state (optional, for validation)
        require_in_play: If True, validate target exists in cards_in_play

    Returns:
        str | None: Target instance ID if provided and valid, None otherwise
    """
    if not params or "target" not in params:
        return None

    target_id = params["target"]

    # Optionally validate target exists in play
    if require_in_play and state:
        if not state.get_card_state(target_id):
            return None

    return target_id
