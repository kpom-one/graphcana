"""
Ink action conditions.

Checks if a player can add a card to their inkwell.
"""

from constants import Zone


def can_ink_card(state, player_id):
    """
    Check if player can ink a card this turn.

    Rules:
    - Must have drops available (base 1/turn, can be increased by cards like Sail)
    - Must have cards in hand
    - Happens during main phase

    Args:
        state: Game state
        player_id: Player attempting to ink

    Returns:
        bool: True if player can ink
    """
    # Check if it's this player's turn
    if state.get_active_player() != player_id:
        return False

    # Check if player has drops available
    drops = state.get_player_drops_available(player_id)
    if drops <= 0:
        return False

    # Check if player has cards in hand
    hand = state.get_cards_in_zone(player_id, Zone.HAND)
    if not hand:
        return False

    return True
