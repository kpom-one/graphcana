"""
Quest action conditions.

Checks if a character can quest for lore.
"""


def can_quest(state, player_id, instance_id):
    """
    Check if a character can quest.

    Rules:
    - Must be a character
    - Must be in play
    - Must not be exerted
    - Must not have summoning sickness (unless has Rush)
    - Active player only

    Args:
        state: Game state
        player_id: Player attempting to quest
        instance_id: Character instance ID to quest with

    Returns:
        bool: True if character can quest
    """
    # Check if it's this player's turn
    if state.get_active_player() != player_id:
        return False

    # Get card state from instance ID
    card_state = state.get_card_state(instance_id)
    if not card_state:
        return False

    # Check if owned by player
    if card_state.get("owner") != player_id:
        return False

    # Check if exerted
    if card_state.get("exerted", False):
        return False

    # Get the card name for looking up properties
    card_name = card_state.get("card_name", instance_id)

    # Check for summoning sickness
    # No keyword bypasses summoning sickness for questing
    # (Rush only affects challenging, not questing)
    current_turn = state.get_turn()
    entered_turn = card_state.get("entered_turn", current_turn)

    if entered_turn >= current_turn:
        return False  # Summoning sick - cannot quest the turn they enter play

    return True


def can_quest_exerted(state, player_id, card_name):
    """
    Check if character can quest while exerted (special ability).

    Some cards allow questing without exerting or while already exerted.

    Args:
        state: Game state
        player_id: Player
        card_name: Character

    Returns:
        bool: True if can quest exerted
    """
    # Check if it's this player's turn
    if state.get_active_player() != player_id:
        return False

    # Check if card is in play
    if not state.find_card_by_name(card_name, player_id):
        return False

    # TODO: Check for specific abilities that allow this
    # For now, just check if card exists
    return True
