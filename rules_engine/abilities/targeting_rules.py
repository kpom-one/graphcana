"""
Targeting rule functions.

Reusable graph query predicates for card abilities.
All functions have signature: (state, player, source, card_id) -> bool

These are pure predicates - they just answer "does this card match?"
Used for both:
- Active targeting (can_target): "Can I choose this card?"
- Passive selection (target_selector): "Does this card match the filter?"
"""

from ..queries import get_opponent


# ============================================================
# Basic Targeting Rules
# ============================================================

def any_character(state, player, source, card_id):
    """Target any character in play."""
    return state.G.nodes.get(card_id, {}).get("type") == "character"


def any_character_or_item(state, player, source, card_id):
    """Target any character or item in play."""
    return state.G.nodes.get(card_id, {}).get("type") in ["character", "item"]


def any_player(state, player, source, card_id):
    """Target any player."""
    return card_id in ["p1", "p2"]


def other_character(state, player, source, card_id):
    """Target any character except the source."""
    return (
        state.G.nodes.get(card_id, {}).get("type") == "character" and
        card_id != source
    )


# ============================================================
# Ownership-Based Targeting
# ============================================================

def your_character(state, player, source, card_id):
    """Target your own character."""
    return (
        state.G.nodes.get(card_id, {}).get("owner") == player and
        state.G.nodes.get(card_id, {}).get("type") == "character"
    )


def opponent_character(state, player, source, card_id):
    """Target opponent's character."""
    opponent = get_opponent(player)
    return (
        state.G.nodes.get(card_id, {}).get("owner") == opponent and
        state.G.nodes.get(card_id, {}).get("type") == "character"
    )


# ============================================================
# Zone-Based Targeting
# ============================================================

def card_in_your_hand(state, player, source, card_id):
    """Target a card in your hand."""
    return (
        state.G.nodes.get(card_id, {}).get("owner") == player and
        state.G.nodes.get(card_id, {}).get("zone") == "hand" and
        state.G.nodes.get(card_id, {}).get("type") == "card_in_zone"
    )


def character_in_hand_max_cost(max_cost):
    """
    Factory function: Returns a targeting rule for characters in hand up to max_cost.

    Usage: CHARACTER_IN_HAND_COST_2 = character_in_hand_max_cost(2)
    """
    def targeting_rule(state, player, source, card_id):
        from ..cards.card_lookup import get_card

        node = state.G.nodes.get(card_id, {})
        if not (node.get("owner") == player and
                node.get("zone") == "hand" and
                node.get("type") == "card_in_zone"):
            return False

        card_name = node.get("card_name")
        if not card_name:
            return False

        card = get_card(card_name)
        if not card:
            return False

        # Check if it's a character and costs max_cost or less
        if "Character" not in card.card_type():
            return False

        return card.cost() <= max_cost

    return targeting_rule


# ============================================================
# Composite Targeting (for complex cards)
# ============================================================

def your_character_including_self(state, player, source, card_id):
    """Target your own character (including the source card itself)."""
    return (
        state.G.nodes.get(card_id, {}).get("owner") == player and
        state.G.nodes.get(card_id, {}).get("type") == "character"
    )


def your_other_characters(state, player, source, card_id):
    """Target your own characters excluding the source."""
    return (
        state.G.nodes.get(card_id, {}).get("owner") == player and
        state.G.nodes.get(card_id, {}).get("type") == "character" and
        card_id != source
    )


# ============================================================
# Exported Query Functions
# ============================================================

# All exported as clean, descriptive names
# Use these in card_configs.py for both can_target and target_selector

ANY_CHARACTER = any_character
ANY_CHARACTER_OR_ITEM = any_character_or_item
ANY_PLAYER = any_player
OTHER_CHARACTER = other_character
YOUR_CHARACTER = your_character
YOUR_OTHER_CHARACTERS = your_other_characters
OPPONENT_CHARACTER = opponent_character
CARD_IN_YOUR_HAND = card_in_your_hand
YOUR_CHARACTER_INCLUDING_SELF = your_character_including_self

# Cost-filtered targeting (factory functions)
CHARACTER_IN_HAND_COST_2 = character_in_hand_max_cost(2)
