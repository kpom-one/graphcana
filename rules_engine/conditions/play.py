"""
Play card conditions.

Checks if a player can play a card from hand.
"""

from ..cards.card_lookup import get_card


def can_play_card(state, player_id, card_name):
    """
    Check if player can play a specific card.

    Rules:
    - Card must be in hand (or known to be playable)
    - Must have enough ink
    - Must be active player's turn

    Args:
        state: Game state
        player_id: Player attempting to play
        card_name: Name of card to play

    Returns:
        bool: True if card can be played
    """
    # Check if it's this player's turn
    if state.get_active_player() != player_id:
        return False

    # Look up card data
    card = get_card(card_name)
    if not card:
        # Unknown card - assume it can be played if in hand
        # (for placeholder cards)
        return True

    # Check ink cost
    cost = card.cost()
    available = state.get_player_ink_available(player_id)

    if available < cost:
        return False

    # TODO: Check card-specific play restrictions
    # TODO: Check for cost reduction effects (Shift, etc.)

    return True


def calculate_play_cost(state, player_id, card_name):
    """
    Calculate actual cost to play a card (including modifiers).

    Args:
        state: Game state
        player_id: Player playing the card
        card_name: Card to play

    Returns:
        int: Actual ink cost
    """
    base_cost = get_card_cost(card_name)

    # TODO: Apply cost reduction effects
    # - Shift (if valid target in play)
    # - Other cost reduction abilities

    return base_cost
