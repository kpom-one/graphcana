#!/usr/bin/env python3
"""
Keyword effects for cards.

Handles automatic effect creation for keywords like Challenger, Resist, etc.
"""

from constants import Keyword, Expiration
from rules_engine.cards.card_lookup import get_card
from rules_engine.state_protocol import GameStateProtocol


def apply_keyword_effects(state: GameStateProtocol, instance_id: str, card_name: str):
    """
    Create static effects for card keywords (Challenger, Resist, etc.).

    This is called when a card enters play to set up its keyword effects.

    Args:
        state: Game state
        instance_id: Instance ID of card that just entered play
        card_name: Name of the card
    """
    card = get_card(card_name)
    if not card:
        return

    keywords = card.keywords()

    # Challenger: +2 strength when challenging (per keyword)
    challenger_count = keywords.count(Keyword.CHALLENGER)
    if challenger_count > 0:
        state.create_static_effect(
            effect_name=f"challenger-keyword",
            source_id=instance_id,
            modifications={"challenger": challenger_count * 2},
            targets=[instance_id],
            expires=Expiration.PERMANENT
        )

    # Resist: -1 damage taken (per keyword)
    resist_count = keywords.count(Keyword.RESIST)
    if resist_count > 0:
        state.create_static_effect(
            effect_name=f"resist-keyword",
            source_id=instance_id,
            modifications={"resist": resist_count},
            targets=[instance_id],
            expires=Expiration.PERMANENT
        )
