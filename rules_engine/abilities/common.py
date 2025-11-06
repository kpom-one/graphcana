"""
Common card effects.

All effects either:
1. Modify stats (lore, damage, strength, etc.)
2. Change zones (move cards between zones)

No stack, no interrupts - effects resolve immediately.
"""

from constants import Zone


def grant_drops(state, player_id, amount=1):
    """
    Grant additional drops this turn.

    Used by cards like Sail the Azurite Sea.
    """
    current_drops = state.get_player_drops_available(player_id)
    state.refill_drops(player_id, current_drops + amount)


def discard_card(state, player_id, card_name):
    state.move_card_between_zones(card_name, player_id, Zone.HAND, player_id, Zone.DISCARD)


def discard_all_cards(state, player_id):
    cards = state.get_cards_in_zone(player_id, Zone.HAND)
    for card_name in cards[:]:
        state.move_card_between_zones(card_name, player_id, Zone.HAND, player_id, Zone.DISCARD)

    cards = state.get_cards_in_zone(player_id, Zone.DISCARD)


def draw_card(state, player_id, num=1):
    """
    Draw cards from deck to hand.

    Uses deck_orders and deck_positions from graph metadata for deterministic draws.
    Creates actual card nodes for known drawn cards.
    """
    from constants import Zone

    deck_orders = state.G.graph.get("deck_orders", {})
    deck_positions = state.G.graph.get("deck_positions", {})
    deck_instance_ids = state.G.graph.get("deck_instance_ids", {})

    if not deck_orders or player_id not in deck_orders:
        # No deck order available - can't draw specific cards
        return

    deck_order = deck_orders[player_id]
    deck_pos = deck_positions.get(player_id, 0)

    for i in range(num):
        if deck_pos >= len(deck_order):
            # No more cards in deck
            break

        # Get the next card from deck order
        card_name = deck_order[deck_pos]

        # Get the instance_id for this card if available
        instance_id = None
        if player_id in deck_instance_ids and deck_pos < len(deck_instance_ids[player_id]):
            instance_id = deck_instance_ids[player_id][deck_pos]

        deck_pos += 1

        # Create card node in hand with instance tracking
        state.add_card_to_zone(player_id, Zone.HAND, card_name, instance_id=instance_id)

    # Update deck position
    state.G.graph["deck_positions"][player_id] = deck_pos

    # Update deck count
    deck_zone = f"{player_id}-{Zone.DECK}"
    if deck_zone in state.G:
        state.G.nodes[deck_zone]["card_count"] = len(deck_order) - deck_pos


def peek_top_card(state, player_id):
    """
    Look at the top card of a player's deck without drawing it.

    Returns:
        str: Card name, or None if deck is empty
    """
    deck_orders = state.G.graph.get("deck_orders", {})
    deck_positions = state.G.graph.get("deck_positions", {})

    if not deck_orders or player_id not in deck_orders:
        return None

    deck_order = deck_orders[player_id]
    deck_pos = deck_positions.get(player_id, 0)

    if deck_pos >= len(deck_order):
        # No more cards in deck
        return None

    return deck_order[deck_pos]


def move_top_to_hand(state, player_id):
    """
    Move the top card of a player's deck to their hand.

    This is functionally equivalent to draw_card(state, player_id, 1),
    but provided for semantic clarity in ability implementations.

    Returns:
        str: Card name that was moved, or None if deck is empty
    """
    card_name = peek_top_card(state, player_id)
    if card_name:
        draw_card(state, player_id, 1)
    return card_name


def move_top_to_bottom(state, player_id):
    """
    Move the top card of a player's deck to the bottom.

    Args:
        state: Game state
        player_id: Player whose deck to manipulate

    Returns:
        str: Card name that was moved, or None if deck is empty
    """
    deck_orders = state.G.graph.get("deck_orders", {})
    deck_positions = state.G.graph.get("deck_positions", {})

    if not deck_orders or player_id not in deck_orders:
        return None

    deck_order = deck_orders[player_id]
    deck_pos = deck_positions.get(player_id, 0)

    if deck_pos >= len(deck_order):
        # No more cards in deck
        return None

    # Get the top card
    card_name = deck_order[deck_pos]

    # Remove it from current position and append to end
    remaining_deck = deck_order[deck_pos + 1:]
    new_deck = remaining_deck + [card_name]

    # Reconstruct full deck order (already-drawn cards + new order)
    state.G.graph["deck_orders"][player_id] = deck_order[:deck_pos] + new_deck

    # Deck position doesn't change since we removed the top card
    # (the next card is now at the same position)

    # Update deck count
    from constants import Zone
    deck_zone = f"{player_id}-{Zone.DECK}"
    if deck_zone in state.G:
        state.G.nodes[deck_zone]["card_count"] = len(new_deck)

    return card_name


def gain_lore(state, player_id, amount):
    """Add lore to player's total."""
    state.add_lore(player_id, amount)


def deal_damage(state, instance_id, amount):
    """Deal damage to a card in play (by instance_id)."""
    state.damage_card(instance_id, amount)


def heal_damage(state, instance_id, amount):
    """Heal damage from a card in play (by instance_id)."""
    card_state = state.get_card_state(instance_id)
    if card_state:
        current_damage = card_state.get("damage", 0)
        new_damage = max(0, current_damage - amount)
        # Set damage directly (need to update graph node)
        state.G.nodes[instance_id]["damage"] = new_damage

        # Sync WHILE_UNDAMAGED effects after healing
        state.sync_conditional_static_effects(instance_id)


def exert_card(state, instance_id):
    """Exert a card in play (by instance_id)."""
    state.exert_card(instance_id)


def ready_card(state, instance_id):
    """Ready a card in play (by instance_id)."""
    state.ready_card(instance_id)


def ink_card_from_hand(state, player_id, card_id, exerted=True):
    """
    Move a card from hand to inkwell and give them +1 ink.
    Does not consume a drop - used for abilities like Tipo.

    Args:
        state: Game state
        player_id: Player who gets the ink
        card_id: Card ID in hand to ink
        exerted: If True, ink enters exerted (not available this turn). Defaults to True.
    """
    success, instance_id = state.remove_card_from_zone(player_id, Zone.HAND, card_id)
    if not success:
        return False

    state.add_card_to_zone(player_id, Zone.INKWELL, card_id, instance_id=instance_id)
    state.add_ink(player_id, amount=1, exerted=exerted)
    return True


def ink_card_from_play(state, player_id, instance_id, exerted=True):
    """
    Move a card from play to a player's inkwell and give them +1 ink.

    Args:
        state: Game state
        player_id: Player who gets the ink
        instance_id: Instance ID of card in play to ink
        exerted: If True, ink enters exerted (not available this turn). Defaults to True.
    """
    # Get card name from instance
    card_state = state.get_card_state(instance_id)
    if not card_state:
        return False

    card_name = card_state.get("card_name", instance_id.split(".")[0])

    # Remove from play
    state.remove_card_from_play(instance_id)

    # Add to player's inkwell
    state.add_card_to_zone(player_id, Zone.INKWELL, card_name)

    # Give player +1 ink (exerted means not available this turn)
    state.add_ink(player_id, amount=1, exerted=exerted)

    return True


def bounce_to_hand(state, player_id, instance_id):
    """
    Return a card from play to its owner's hand.

    Args:
        state: Game state
        player_id: Owner of the card
        instance_id: Instance ID of card to bounce
    """
    card_state = state.get_card_state(instance_id)
    if not card_state:
        return False

    card_name = card_state.get("card_name", instance_id.split(".")[0])

    # Remove from play
    state.remove_card_from_play(instance_id)

    # Add to hand
    state.add_card_to_zone(player_id, Zone.HAND, card_name)

    return True


def banish_card(state, player_id, instance_id):
    """
    Banish a card from play to discard.

    Args:
        state: Game state
        player_id: Owner of the card
        instance_id: Instance ID of card to banish
    """
    card_state = state.get_card_state(instance_id)
    if not card_state:
        return False

    card_name = card_state.get("card_name", instance_id.split(".")[0])

    # Remove from play
    state.remove_card_from_play(instance_id)

    # Add to discard
    state.add_card_to_zone(player_id, Zone.DISCARD, card_name)

    return True


def get_current_strength(state, instance_id):
    """
    Get a character's current strength (base + modifications).

    Args:
        state: Game state
        instance_id: Instance ID of character

    Returns:
        int: Current strength value
    """
    from ..cards.card_lookup import get_card

    card_state = state.get_card_state(instance_id)
    if not card_state:
        return 0

    card_name = card_state.get("card_name", instance_id)
    card = get_card(card_name)
    base_strength = card.strength() if card else 0
    mods = state.get_modifications_for_card(instance_id)
    return base_strength + mods.get("strength", 0)


def play_character_for_free(state, player_id, card_name):
    """
    Play a character from hand for free (no ink cost).

    Used by abilities like Lady - Family Dog's "Someone to Care For".

    Args:
        state: Game state
        player_id: Player playing the character
        card_name: Name of the card to play from hand

    Returns:
        bool: True if successful, False otherwise
    """
    from ..cards.card_lookup import get_card
    from ..abilities.card_configs import CARD_ABILITIES
    from ..abilities.resolution import get_triggered_abilities

    # Check if card is in hand
    if card_name not in state.get_cards_in_zone(player_id, Zone.HAND):
        return False

    # Remove from hand and preserve instance_id
    success, hand_instance_id = state.remove_card_from_zone(player_id, Zone.HAND, card_name)
    if not success:
        return False

    # Reuse instance ID from hand, or generate new one if not available
    if hand_instance_id:
        instance_id = hand_instance_id
    else:
        instance_id = state.get_next_instance_id(card_name, line_number=None)

    # Get current turn and card data
    current_turn = state.get_turn()
    card = get_card(card_name)

    # Add character to play (cost is 0 for free play)
    state.play_card_to_board(instance_id, card_name, player_id, "Character", current_turn, cost=0)

    # Trigger on-play abilities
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

    return True
