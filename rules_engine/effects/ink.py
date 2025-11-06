"""
Ink action effects.

Execute adding a card to inkwell.
"""

from constants import Zone


def execute_ink(state, player_id, card_name):
    """
    Execute inking a card.

    Moves card from hand to inkwell and increases ink pool.
    Consumes 1 drop.

    Args:
        state: GraphGameState (mutated in place)
        player_id: Player inking the card
        card_name: Card being inked (for tracking)

    Returns:
        bool: True if successful
    """
    # Check if player has drops available
    if not state.use_drop(player_id):
        return False

    # Remove card from hand and preserve instance_id
    removed, instance_id = state.remove_card_from_zone(player_id, Zone.HAND, card_name)
    if not removed:
        # Refund drop since we failed
        state.refill_drops(player_id, state.get_player_drops_available(player_id) + 1)
        return False

    # Add card to inkwell with same instance_id
    state.add_card_to_zone(player_id, Zone.INKWELL, card_name, instance_id=instance_id)

    # Increase ink pool and available ink
    state.add_ink(player_id, amount=1)

    return True
