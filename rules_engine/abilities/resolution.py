"""
Ability resolution functions.

Functions for dispatching and querying ability information.
This is the "glue" layer between card configs and ability implementations.
"""

from .implementations import ABILITIES
from .card_configs import CARD_ABILITIES


def resolve_card_effect(state, player_id, card_name, source_id=None, params=None):
    """
    Resolve a card's effect immediately.

    For Actions/Songs: card_name maps directly to ability function
    For Characters: check on_play triggers

    Args:
        state: Game state
        player_id: Player resolving the effect
        card_name: Name of the card (e.g., "sail-the-azurite-sea")
        source_id: Instance ID of the card (for in-play cards)
        params: Parameters for the effect (e.g., {"target": "..."})

    Returns:
        bool: True if effect resolved, False otherwise
    """
    card_def = CARD_ABILITIES.get(card_name)

    # Check if this is an action/song (has direct config, not on_play or static_ability)
    if card_def is not None and "on_play" not in card_def and "static_ability" not in card_def:
        # Action/Song: card_name IS the ability name
        ability_fn = ABILITIES.get(card_name)
        if ability_fn:
            result = ability_fn(state, player_id, source_id, params)
            return result

    # Character: check on_play triggers
    on_play = card_def.get("on_play", {}) if card_def else {}
    if on_play:
        for ability_name, ability_def in on_play.items():
            ability_fn = ABILITIES.get(ability_name)
            if ability_fn:
                ability_fn(state, player_id, source_id, params)
        return True

    return False


def resolve_ability(state, ability_name, player_id, source_id=None, params=None):
    """
    Resolve a specific ability by name.
    Used for bag resolution.

    Args:
        state: Game state
        ability_name: Name of the ability (e.g., "what-happens-now")
        player_id: Player resolving the ability
        source_id: Instance ID of the source card
        params: Parameters for the ability

    Returns:
        bool: True if ability resolved successfully, False if failed or doesn't exist
    """
    ability_fn = ABILITIES.get(ability_name)
    if ability_fn:
        result = ability_fn(state, player_id, source_id, params)
        # Ability functions should return True/False, but handle None for backwards compat
        return result if result is not None else True
    return False


def get_triggered_abilities(card_name, trigger_type="on_play"):
    """
    Get list of ability names that should be added to bag for this card.

    Args:
        card_name: Name of the card
        trigger_type: Type of trigger (e.g., "on_play", "static_ability")

    Returns:
        list: List of ability names
    """
    card_def = CARD_ABILITIES.get(card_name, {})
    triggers = card_def.get(trigger_type, {})
    return list(triggers.keys())


def is_ability_optional(ability_name):
    """
    Check if an ability is optional (can be declined).

    Args:
        ability_name: Name of the ability

    Returns:
        bool: True if optional, False otherwise
    """
    # Check if it's a direct ability (keyword/action/song)
    card_def = CARD_ABILITIES.get(ability_name)
    if card_def and "on_play" not in card_def and "on_quest" not in card_def and "static_ability" not in card_def:
        return card_def.get("optional", False)

    # Check character abilities (on_play, on_quest, etc.)
    for card_name, card_def in CARD_ABILITIES.items():
        on_play = card_def.get("on_play", {})
        if ability_name in on_play:
            return on_play[ability_name].get("optional", False)

        on_quest = card_def.get("on_quest", {})
        if ability_name in on_quest:
            return on_quest[ability_name].get("optional", False)
    return False


def get_ability_info(ability_name):
    """
    Get full information about an ability.

    Args:
        ability_name: Name of the ability

    Returns:
        dict: Ability metadata (optional, requires_params, param_options, can_target)
              or None if ability not found
    """
    # Check if it's a direct ability (keyword/action/song)
    card_def = CARD_ABILITIES.get(ability_name)
    if card_def and "on_play" not in card_def and "static_ability" not in card_def:
        return {
            "optional": card_def.get("optional", False),
            "requires_params": card_def.get("requires_params", False),
            "param_options": card_def.get("param_options", []),
            "can_target": card_def.get("can_target"),
        }

    # Check character abilities (on_play, on_quest, etc.)
    for card_name, card_def in CARD_ABILITIES.items():
        # Check on_play abilities
        on_play = card_def.get("on_play", {})
        if ability_name in on_play:
            ability_def = on_play[ability_name]
            return {
                "optional": ability_def.get("optional", False),
                "requires_params": ability_def.get("requires_params", False),
                "param_options": ability_def.get("param_options", []),
                "can_target": ability_def.get("can_target"),
            }

        # Check on_quest abilities
        on_quest = card_def.get("on_quest", {})
        if ability_name in on_quest:
            ability_def = on_quest[ability_name]
            return {
                "optional": ability_def.get("optional", False),
                "requires_params": ability_def.get("requires_params", False),
                "param_options": ability_def.get("param_options", []),
                "can_target": ability_def.get("can_target"),
            }
    return None


def add_targeting_edges_for_ability(state, ability_name, player_id, source_id):
    """
    Add can_target edges for an ability that failed to resolve due to missing params.

    This is called when the user attempts to resolve an ability without providing
    the required target parameter. The incomplete log line is the context.

    Args:
        state: Game state
        ability_name: Name of the ability
        player_id: Player attempting to resolve the ability
        source_id: Source card instance ID

    Returns:
        bool: True if edges were added successfully, False if ability not found
    """
    from constants import EdgeType

    # Get ability configuration
    ability_info = get_ability_info(ability_name)
    if not ability_info:
        return False

    can_target_fn = ability_info.get("can_target")
    if not can_target_fn:
        # No targeting function - can't add edges
        return False

    # Find the ability node in the bag
    ability_node = None
    for node in state.G.nodes():
        if (state.G.nodes[node].get("type") == "ability" and
            state.G.nodes[node].get("ability") == ability_name):
            ability_node = node
            break

    if not ability_node:
        return False

    # Remove can_accept/decline edges since we're now showing targets
    edges_to_remove = []
    for u, v, key, data in state.G.edges(ability_node, keys=True, data=True):
        if data.get('type') in [EdgeType.CAN_ACCEPT, EdgeType.CAN_DECLINE]:
            edges_to_remove.append((u, v, key))
    for u, v, key in edges_to_remove:
        state.G.remove_edge(u, v, key)

    # Add can_target edges for valid targets
    # Check all nodes (abilities can target cards in play, hand, discard, etc.)
    for target_id in state.G.nodes():
        if can_target_fn(state, player_id, source_id, target_id):
            # For cards in zones (hand, discard), use card_name
            # For cards in play, use instance_id
            node = state.G.nodes[target_id]
            if node.get("type") == "card_in_zone":
                # Card in hand/discard/etc - use card name
                target_param = node.get("card_name", target_id)
            else:
                # Card in play or other node - use node ID
                target_param = target_id

            state.G.add_edge(
                ability_node,
                target_id,
                type=EdgeType.CAN_TARGET,
                action_line=f"+ target:{target_param}"
            )

    return True
