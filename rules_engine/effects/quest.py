"""
Quest action effects.

Execute questing with a character to gain lore.
"""

from constants import Keyword
from ..cards.card_lookup import get_card


def execute_quest(state, player_id, instance_id):
    """
    Execute questing with a character.

    Steps:
    1. Validate can_quest action edge exists
    2. Exert the character
    3. Add lore equal to character's lore value
    4. Trigger on_quest abilities (e.g., Big Prize)

    Args:
        state: GraphGameState (mutated in place)
        player_id: Player questing
        instance_id: Character instance ID

    Returns:
        bool: True if successful
    """
    # Check if can_quest action edge exists in graph (to player's lore zone)
    lore_zone = f"{player_id}-lore"
    if not state.has_action_edge(instance_id, lore_zone, 'can_quest'):
        return False

    # Get card info
    card_state = state.get_card_state(instance_id)
    if not card_state:
        return False

    card_name = card_state.get("card_name", instance_id)

    # Exert the character
    state.exert_card(instance_id)

    # Add lore
    card = get_card(card_name)
    lore_value = card.lore() if card else 0
    state.add_lore(player_id, lore_value)

    # Check if card has Support keyword - if so, add trigger to bag
    if card and Keyword.SUPPORT in card.keywords():
        state.add_trigger_to_bag('support', player_id, instance_id)

    # Check for on_quest triggered abilities
    from ..abilities.resolution import get_triggered_abilities
    triggered = get_triggered_abilities(card_name, trigger_type="on_quest")
    for ability_name in triggered:
        state.add_trigger_to_bag(ability_name, player_id, instance_id)

    return True


# execute_quest_exerted removed - Q: was a made-up ability that doesn't exist
