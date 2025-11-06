"""
Damage and banishment effects.

Core infrastructure for dealing damage and checking state-based actions.
"""

from constants import Zone
from ..cards.card_lookup import get_card


def deal_damage(state, source_id, target_id, amount):
    """
    Deal damage from source to target (with Resist reduction).

    This is the rules engine entry point for damage - it handles all game
    logic (Resist, prevention, etc.) before applying to state.

    Args:
        state: GraphGameState
        source_id: Instance ID of damage source (or None for non-card sources)
        target_id: Instance ID of target character
        amount: Base damage amount

    Returns:
        int: Actual damage dealt (after Resist and other modifiers)
    """
    target_card = state.get_card_state(target_id)
    if not target_card:
        return 0

    # Apply Resist reduction (game rule)
    mods = state.get_modifications_for_card(target_id)
    resist = mods.get("resist", 0)
    final_damage = max(0, amount - resist)

    # Apply final damage to state (primitive mutation)
    current_damage = target_card.get("damage", 0)
    state.G.nodes[target_id]["damage"] = current_damage + final_damage

    # Sync WHILE_UNDAMAGED effects after damage changes
    state.sync_conditional_static_effects(target_id)

    # Check if this should banish the character (state-based action)
    check_banishment(state, target_id)

    return final_damage


def check_banishment(state, character_id):
    """
    State-based action: Check if character should be banished.
    If damage >= willpower, move to discard.

    Args:
        state: GraphGameState
        character_id: Instance ID of character to check

    Returns:
        bool: True if character was banished
    """
    card_state = state.get_card_state(character_id)
    if not card_state:
        return False

    card_name = card_state.get("card_name", character_id.split(".")[0])

    # Look up willpower from card database
    card = get_card(card_name)
    willpower = card.willpower() if card else 0

    damage = card_state.get("damage", 0)

    # Check if damage >= willpower
    if damage >= willpower and willpower > 0:
        # Banish the character
        owner = card_state.get("owner")

        # Remove from play
        state.remove_card_from_play(character_id)

        # Add to discard pile
        if owner:
            state.add_card_to_zone(owner, Zone.DISCARD, card_name)

        # Future: Trigger "leaves play" / "enters discard" effects

        return True

    return False
