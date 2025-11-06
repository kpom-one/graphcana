"""
Ability implementations - pure functional effects.

All ability functions have signature: (state, player_id, source_id, params=None)
Returns: bool (True if resolved, False if awaiting target/failed)

This is the "what" - what actually happens when an ability resolves.
"""

from constants import Zone, Expiration
from .common import (
    grant_drops, draw_card, discard_card, discard_all_cards,
    ink_card_from_hand, ink_card_from_play,
    bounce_to_hand, banish_card, gain_lore, exert_card, get_current_strength,
    play_character_for_free, peek_top_card, move_top_to_hand, move_top_to_bottom
)
from ..effects.damage import deal_damage
from ..queries import get_opponent


# ============================================================
# Simple Abilities (lambdas)
# ============================================================

ABILITIES = {
    # Actions
    "sail-the-azurite-sea": lambda state, player, src, params=None: (
        grant_drops(state, player, 1),
        draw_card(state, player),
        True
    )[-1],

    # Songs
    "second-star-to-the-right": lambda state, player, src, params=None: (
        draw_card(state, params.get("target", player), 5),
        True
    )[-1],

    "fire-the-cannons": lambda state, player, src, params=None: (
        deal_damage(state, src, params["target"], 2) if params and "target" in params else None,
        True if params and "target" in params else False
    )[-1],

    # Character abilities (simple)
    "someone-to-care-for": lambda state, player, src, params=None: (
        play_character_for_free(state, player, params["target"])
        if params and "target" in params
        else False
    ),

    # Character abilities (simple)
    "what-happens-now": lambda state, player, src, params=None: (
        draw_card(state, player),
        True
    )[-1],

    "drastic-measures": lambda state, player, src, params=None: (
        discard_all_cards(state, player),
        draw_card(state, player, 2),
        True
    )[-1],
}


# ============================================================
# Complex Abilities (multi-line implementations)
# ============================================================

def strength_of_a_raging_fire(state, player_id, source_id, params=None):
    """Deal damage equal to number of characters you have in play."""
    if not params or "target" not in params:
        return False
    target_id = params["target"]
    character_count = len(state.get_cards_in_play(player_id))
    deal_damage(state, source_id, target_id, character_count)
    return True


def madam_mim_a_little_game(state, player_id, source_id, params=None):
    """Banish Mim or bounce another character."""
    if not params or "target" not in params:
        return False
    target_id = params["target"]

    # If targeting herself, banish. Otherwise, bounce.
    if target_id == source_id:
        banish_card(state, player_id, source_id)
    else:
        bounce_to_hand(state, player_id, target_id)
    return True


def hades_is_there_a_downside(state, player_id, source_id, params=None):
    """Put opponent's character into their inkwell."""
    if not params or "target" not in params:
        return False
    target_id = params["target"]
    ink_card_from_play(state, get_opponent(player_id), target_id)
    return True


def support(state, player_id, source_id, params=None):
    """Support: Give another character +X strength this turn (X = this card's strength)."""
    if not params or "target" not in params:
        return False

    current_strength = get_current_strength(state, source_id)

    state.create_static_effect(
        effect_name="support",
        source_id=source_id,
        modifications={"strength": current_strength},
        targets=[params["target"]],
        expires=Expiration.END_OF_TURN
    )
    return True


def hypnotic_strength(state, player_id, source_id, params=None):
    """Draw a card. Chosen character gains Challenger +2 this turn."""
    draw_card(state, player_id)

    if not params or "target" not in params:
        return False

    state.create_static_effect(
        effect_name="hypnotic-strength",
        source_id=source_id,
        modifications={"challenger": 2},
        targets=[params["target"]],
        expires=Expiration.END_OF_TURN
    )
    return True


def where_do_i_sign_in(state, player_id, source_id, params=None):
    """Mulan's ability: Draw a card, then discard a card from your hand."""
    draw_card(state, player_id)

    if not params or "target" not in params:
        return False

    discard_card(state, player_id, params["target"])
    return True


def mysterious_advantage(state, player_id, source_id, params=None):
    """Discard a card from your hand to gain 2 lore."""
    if not params or "target" not in params:
        return False

    discard_card(state, player_id, params["target"])
    gain_lore(state, player_id, 2)
    return True


def deep_freeze(state, player_id, source_id, params=None):
    """Exert up to 2 characters and prevent them from readying next turn."""
    if not params or not params.get("target"):
        return False

    # Parse targets - format is "id1:id2" for multiple targets
    target_ids = [tid for tid in params["target"].split(":") if tid and state.get_card_state(tid)]

    if not target_ids:
        return False

    # Exert all targets
    for target_id in target_ids:
        exert_card(state, target_id)

    # Create effect that prevents readying until end of opponent's next turn
    state.create_static_effect(
        effect_name="frozen",
        source_id=source_id,
        modifications={"cant_ready": True},
        targets=target_ids,
        expires=Expiration.END_OF_NEXT_TURN
    )
    return True


def measure_me_again(state, player_id, source_id, params=None):
    """Tipo's ability: Put a card from your hand into your inkwell exerted."""
    if not params or "target" not in params:
        return False

    return ink_card_from_hand(state, player_id, params["target"], exerted=True)


def crystallize(state, player_id, source_id, params=None):
    """Exert chosen opposing character."""
    if not params or "target" not in params:
        return False

    exert_card(state, params["target"])
    return True


def tiny_howl(state, player_id, source_id, params=None):
    """Rhino - One-Sixteenth Wolf: Give opposing character -1 strength until start of your next turn."""
    if not params or "target" not in params:
        return False

    state.create_static_effect(
        effect_name="tiny-howl",
        source_id=source_id,
        modifications={"strength": -1},
        targets=[params["target"]],
        expires=Expiration.END_OF_NEXT_TURN
    )
    return True


def big_prize(state, player_id, source_id, params=None):
    """
    Daisy Duck - Donald's Date: BIG PRIZE

    Each opponent reveals the top card of their deck.
    If it's a character card, they may put it into their hand.
    Otherwise, they put it on the bottom of their deck.
    """
    from ..cards.card_lookup import get_card

    opponent_id = get_opponent(player_id)

    # Peek at opponent's top card
    top_card = peek_top_card(state, opponent_id)

    if not top_card:
        # Opponent's deck is empty
        return True

    # Check if it's a character card
    card = get_card(top_card)
    if not card:
        # Card not found in database, skip
        return True

    is_character = "Character" in card.card_type()

    if is_character:
        # Character card - move to hand
        move_top_to_hand(state, opponent_id)
    else:
        # Not a character - move to bottom
        move_top_to_bottom(state, opponent_id)

    return True


# Register complex abilities
ABILITIES.update({
    "strength-of-a-raging-fire": strength_of_a_raging_fire,
    "a-little-game": madam_mim_a_little_game,
    "is-there-a-downside-to-this": hades_is_there_a_downside,
    "mysterious-advantage": mysterious_advantage,
    "deep-freeze": deep_freeze,
    "support": support,
    "hypnotic-strength": hypnotic_strength,
    "where-do-i-sign-in": where_do_i_sign_in,
    "measure-me-again": measure_me_again,
    "crystallize": crystallize,
    "tiny-howl": tiny_howl,
    "big-prize": big_prize,
})
