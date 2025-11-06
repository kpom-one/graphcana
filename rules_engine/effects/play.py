"""
Play card effects.

Execute playing a card from hand to play area.
"""

import sys
from constants import Zone
from ..cards.card_lookup import get_card
from ..abilities import resolve_card_effect, get_triggered_abilities
from ..abilities import CARD_ABILITIES


def is_in_hand(state, player_id, card_name):
    """Check if card is in hand (treating placeholder cards as wildcards)."""
    hand = state.get_cards_in_zone(player_id, Zone.HAND)

    # Direct match
    if card_name in hand:
        return True

    # If hand has placeholders, treat as wildcard
    # Placeholders can be either hand_ or deck_ (drawn cards keep deck names)
    if any(card.startswith(f"{player_id}_hand_") or card.startswith(f"{player_id}_deck_") for card in hand):
        return True

    return False


def execute_play(state, player_id, card_name, line_number=None, params=None):
    """
    Execute playing a card.

    Steps:
    1. Check card is in hand
    2. Pay ink cost
    3. Remove from hand (specific card or placeholder)
    4. Characters/Items → play zone, Actions/Songs → discard
    5. Set initial card state

    Args:
        state: Game state (mutated in place)
        player_id: Player playing the card
        card_name: Card being played (always known)
        line_number: Log line number (used for instance ID)
        params: Optional parameters dict for card effects (e.g., {"target": "instance-id"})

    Returns:
        bool: True if successful
    """
    # Check if card is in hand
    if not is_in_hand(state, player_id, card_name):
        return False

    # Look up card data
    card = get_card(card_name)

    # Pay cost
    cost = card.cost() if card else 0
    if not state.spend_ink(player_id, cost):
        return False

    # Remove specific card from hand (or first placeholder if wildcarding)
    # Capture instance_id to preserve card identity across zones
    hand_instance_id = None
    hand = state.get_cards_in_zone(player_id, Zone.HAND)
    if card_name in hand:
        success, hand_instance_id = state.remove_card_from_zone(player_id, Zone.HAND, card_name)
    else:
        # Remove first card (wildcard mode)
        if hand:
            success, hand_instance_id = state.remove_card_from_zone(player_id, Zone.HAND, card_name)

    # Determine destination based on card type
    if not card:
        # Unknown card - assume it's a character/item
        destination = Zone.PLAY
    elif "Action" in card.card_type() or "Song" in card.card_type():
        # Actions and Songs go directly to discard after resolving
        destination = Zone.DISCARD
    else:
        # Characters and Items go to play
        destination = Zone.PLAY

    # Move to destination zone
    if destination == Zone.PLAY:
        # Reuse instance ID from hand, or generate new one if not available
        if hand_instance_id:
            instance_id = hand_instance_id
        else:
            instance_id = state.get_next_instance_id(card_name, line_number)

        # Get current turn
        current_turn = state.get_turn()

        # Determine card type
        card_type = "Character" if card and "Character" in card.card_type() else "Item"

        # Add card to play
        state.play_card_to_board(instance_id, card_name, player_id, card_type, current_turn, cost)

        # Check for "When you play" triggers (Characters only)
        if card_type == "Character":
            # Add triggered abilities to bag
            triggered = get_triggered_abilities(card_name, trigger_type="on_play")
            for ability_name in triggered:
                state.add_trigger_to_bag(ability_name, player_id, instance_id)

            # Create static effects for "always" conditions
            card_abilities = CARD_ABILITIES.get(card_name, {})
            static_abilities = card_abilities.get("static_ability", {})

            for ability_name, ability_config in static_abilities.items():
                condition = ability_config.get("condition", "always")
                if condition == "always":
                    mods = ability_config.get("modifications", {})
                    target_selector = ability_config.get("targets")

                    state.create_static_effect(
                        effect_name=ability_name,
                        source_id=instance_id,
                        modifications=mods,
                        expires="permanent",
                        target_selector=target_selector
                    )

            # Turn-conditional static abilities are handled at turn start
            # This allows abilities like "During your turn, gains X"
    else:
        # Actions/Songs: Create as node in play first (limbo state during targeting)
        # This allows targeting edges to point from the action itself

        # Reuse instance ID from hand, or generate new one
        if hand_instance_id:
            instance_id = hand_instance_id
        else:
            instance_id = state.get_next_instance_id(card_name, line_number)

        # Get current turn
        current_turn = state.get_turn()

        # Determine card type
        card_type = "Song" if card and "Song" in card.card_type() else "Action"

        # Add card to play temporarily (resolving state)
        state.play_card_to_board(instance_id, card_name, player_id, card_type, current_turn, cost)

        # Try to resolve effect
        success = resolve_card_effect(state, player_id, card_name, source_id=instance_id, params=params)

        if success:
            # Resolution succeeded - move to discard
            state.remove_card_from_play(instance_id)
            state.add_card_to_zone(player_id, Zone.DISCARD, card_name)
        else:
            # Resolution failed (missing params) - leave in play for targeting
            # Targeting edges will be added by parser
            return False

    return True
