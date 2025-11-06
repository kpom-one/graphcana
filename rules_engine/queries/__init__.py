"""Query functions for game state."""

from ..cards.card_lookup import get_card


def get_opponent(player_id):
    """
    Get opponent's player ID.

    This is the only query function that contains actual logic
    (not just forwarding to state). All other queries should call
    state methods directly.
    """
    return "p2" if player_id == "p1" else "p1"


def has_keyword(state, instance_id, keyword):
    """
    Check if an instance has a specific keyword.

    This queries the game state to get the card name, then looks up the card data.
    """
    card_state = state.get_card_state(instance_id)
    if not card_state:
        return False

    card_name = card_state.get("card_name", instance_id)
    card = get_card(card_name)

    if not card:
        return False

    return keyword in card.keywords()


__all__ = ['get_opponent', 'has_keyword']
