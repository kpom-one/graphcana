"""
Challenge action conditions.

Checks if a character can challenge an opponent's character.
"""

from constants import Keyword
from ..queries import get_opponent, has_keyword


def can_challenge(state, player_id, attacker_id, defender_id):
    """
    Check if attacker can challenge defender.

    Rules:
    - Attacker must be in play and ready (not exerted)
    - Attacker must not have summoning sickness (unless Rush/Challenger)
    - Defender must be opponent's character in play
    - Defender must be exertable (some effects prevent targeting)

    Args:
        state: Game state
        player_id: Attacking player
        attacker_id: Attacking character instance ID
        defender_id: Defending character instance ID

    Returns:
        bool: True if challenge is legal
    """
    # Check if it's this player's turn
    if state.get_active_player() != player_id:
        return False

    # Get attacker state
    attacker_state = state.get_card_state(attacker_id)
    if not attacker_state:
        return False

    # Check if owned by player
    if attacker_state.get("owner") != player_id:
        return False

    # Check if attacker is exerted
    if attacker_state.get("exerted", False):
        return False

    # Check for summoning sickness
    # Rush keyword allows challenging (and questing) the turn they enter play
    if not has_keyword(state, attacker_id, Keyword.RUSH):
        # Must have been in play since before this turn
        current_turn = state.get_turn()
        entered_turn = attacker_state.get("entered_turn", current_turn)
        if entered_turn >= current_turn:
            return False  # Summoning sick

    # Check if defender is opponent's card
    opponent = get_opponent(player_id)
    defender_state = state.get_card_state(defender_id)
    if not defender_state:
        return False

    # Check if owned by opponent
    if defender_state.get("owner") != opponent:
        return False

    # Defender must be exerted to be challenged
    if not defender_state.get("exerted", False):
        return False

    # Check Evasive: defender with Evasive can only be challenged by attacker with Evasive
    if has_keyword(state, defender_id, Keyword.EVASIVE):
        if not has_keyword(state, attacker_id, Keyword.EVASIVE):
            return False

    # TODO: Check for Bodyguard (must challenge bodyguard first)
    # TODO: Check for protection effects

    return True
