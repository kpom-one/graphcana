"""
Challenge action effects.

Execute combat between characters.
"""

from constants import Zone
from ..cards.card_lookup import get_card
from ..queries import get_opponent


def execute_challenge(state, player_id, attacker_id, defender_id):
    """
    Execute a challenge between characters.

    Steps:
    1. Validate can_challenge action edge exists
    2. Exert attacker
    3. Deal damage (attacker's strength to defender, defender's strength to attacker)
    4. Check for banishment (damage >= willpower)
    5. Move banished characters to discard

    Args:
        state: Game state (mutated in place)
        player_id: Attacking player
        attacker_id: Attacking character instance ID
        defender_id: Defending character instance ID

    Returns:
        dict: Result with {attacker_banished, defender_banished}
    """
    result = {
        "attacker_banished": False,
        "defender_banished": False
    }

    # Check if can_challenge action edge exists in graph
    if not state.has_action_edge(attacker_id, defender_id, 'can_challenge'):
        return result

    # Get card states
    attacker_state = state.get_card_state(attacker_id)
    defender_state = state.get_card_state(defender_id)

    if not attacker_state or not defender_state:
        return result

    opponent = get_opponent(player_id)

    # Get the actual card names
    attacker_name = attacker_state.get("card_name", attacker_id)
    defender_name = defender_state.get("card_name", defender_id)

    # Exert attacker
    state.exert_card(attacker_id)

    # Get base stats
    attacker_card = get_card(attacker_name)
    defender_card = get_card(defender_name)

    attacker_strength = attacker_card.strength() if attacker_card else 0
    defender_strength = defender_card.strength() if defender_card else 0
    attacker_willpower = attacker_card.willpower() if attacker_card else 0
    defender_willpower = defender_card.willpower() if defender_card else 0

    # Apply modifications (including Challenger bonus for attacker)
    attacker_mods = state.get_modifications_for_card(attacker_id)
    defender_mods = state.get_modifications_for_card(defender_id)

    attacker_strength += attacker_mods.get("strength", 0) + attacker_mods.get("challenger", 0)
    defender_strength += defender_mods.get("strength", 0)
    attacker_willpower += attacker_mods.get("willpower", 0)
    defender_willpower += defender_mods.get("willpower", 0)

    # Deal damage
    state.damage_card(attacker_id, defender_strength)
    state.damage_card(defender_id, attacker_strength)

    # Re-fetch state after damage
    attacker_state = state.get_card_state(attacker_id)
    defender_state = state.get_card_state(defender_id)

    # Check for banishment
    if attacker_state and attacker_state.get("damage", 0) >= attacker_willpower:
        banish_character(state, player_id, attacker_id)
        result["attacker_banished"] = True

    if defender_state and defender_state.get("damage", 0) >= defender_willpower:
        banish_character(state, opponent, defender_id)
        result["defender_banished"] = True

    return result


def banish_character(state, player_id, instance_id):
    """
    Banish a character (move to discard).

    Args:
        state: GraphGameState
        player_id: Owner of the card
        instance_id: Card instance ID to banish
    """
    # Get the card name from the instance
    card_state = state.get_card_state(instance_id)
    if card_state:
        card_name = card_state.get("card_name", instance_id)
    else:
        card_name = instance_id

    # Remove from play
    state.remove_card_from_play(instance_id)

    # Add to discard pile
    state.add_card_to_zone(player_id, Zone.DISCARD, card_name)
