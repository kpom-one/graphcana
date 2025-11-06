#!/usr/bin/env python3
"""
Action space computation for rules engine.

This module orchestrates the computation of all legal actions (action edges)
based on the current game state. This is the "rules engine" deciding what's
legal - the state layer just stores the results.

ARCHITECTURE NOTE:
This module lives in rules_engine (not game_state) because it contains
game logic about what actions are legal. It depends on GameStateProtocol
interface, not concrete GraphGameState implementation.
"""

import re
from typing import Optional

from constants import Zone, EdgeType, NodeType
from rules_engine.state_protocol import GameStateProtocol

# Import game rule checkers
from rules_engine.conditions.ink import can_ink_card
from rules_engine.conditions.play import can_play_card
from rules_engine.conditions.quest import can_quest
from rules_engine.conditions.challenge import can_challenge
from rules_engine.effects.sing import get_available_singers
from rules_engine.cards.card_lookup import get_card
from rules_engine.abilities import CARD_ABILITIES, get_ability_info
from rules_engine.queries import get_opponent


def update_action_edges(state: GameStateProtocol):
    """
    Update all action edges in the graph based on current state.

    This is the main entry point for rules engine to compute legal actions.
    Called after any state mutation to recompute what's legal.

    PERFORMANCE NOTE (18ms for 96-action game as of 2025-10-23):
    ----------------------------------------------------------------
    This is a full O(n²) recomputation of all possible actions after EVERY mutation.
    Current approach: Clear all action edges, then iterate through all nodes to check all rules.

    FUTURE OPTIMIZATION OPPORTUNITY:
    Instead of full recomputation, use incremental updates:
    - Track which cards/zones were affected by the mutation
    - Only recompute action edges for affected nodes
    - Example: Playing a card only affects that player's hand edges + board edges
    - Example: Exerting a character only affects that character's quest/challenge edges

    Why we haven't optimized yet:
    - Current performance is acceptable (18ms for full game)
    - Typical game has ~10-20 cards in play, ~5-7 in hand
    - Premature optimization adds complexity and potential bugs
    - This refactored version is clear, correct, and easy to test

    When to optimize:
    - Profiling shows this is a bottleneck
    - Running 1000s of game simulations for MCTS/training
    - Real-time play requires <1ms response times

    How to optimize (when needed):
    1. Add dirty flags to track what changed
    2. Implement incremental edge update methods per action type
    3. Only call relevant updaters based on what changed
    4. Profile to ensure optimization actually helps
    ----------------------------------------------------------------
    """
    # Remove all existing action edges
    state.clear_action_edges()

    active_player = state.get_active_player()
    if not active_player:
        return

    # Check if bag has triggers - if so, only bag actions are legal
    bag = state.get_bag_triggers()
    if bag:
        # When bag has triggers, add targeting edges for abilities that need params
        _add_target_action_edges(state, active_player)
        # No other action edges when bag has pending triggers
        return

    # Update each action type using helper methods
    _add_ink_action_edges(state, active_player)
    _add_play_action_edges(state, active_player)
    _add_sing_action_edges(state, active_player)
    _add_quest_action_edges(state, active_player)
    _add_challenge_action_edges(state, active_player)
    _add_target_action_edges(state, active_player)
    _add_pass_action_edge(state, active_player)


# ========== Helper Functions ==========

def _find_card_in_zone_node(state: GameStateProtocol, card_name: str, zone: str, owner: str) -> Optional[str]:
    """
    Find the node ID for a card_in_zone node.

    Helper method to avoid repeated graph iteration.
    Returns the node_id if found, None otherwise.
    """
    for node_id in state.G.nodes():
        node_data = state.G.nodes[node_id]
        if (node_data.get('type') == NodeType.CARD_IN_ZONE and
            node_data.get('card_name') == card_name and
            node_data.get('zone') == zone and
            node_data.get('owner') == owner):
            return node_id
    return None


def _get_sing_together_value(card):
    """Extract Sing Together value from card text, returns None if not a Sing Together song."""
    text = card.text()
    match = re.search(r"Sing Together (\d+)", text)
    return int(match.group(1)) if match else None


# ========== Action Edge Adders ==========

def _add_ink_action_edges(state: GameStateProtocol, active_player: str):
    """Add can_ink edges for all inkable cards in hand."""
    if not can_ink_card(state, active_player):
        return

    hand = state.get_cards_in_zone(active_player, Zone.HAND)
    for card_name in hand:
        card = get_card(card_name)
        if card and card.inkable():
            node_id = _find_card_in_zone_node(state, card_name, Zone.HAND, active_player)
            if node_id:
                state.add_action_edge(
                    node_id,
                    f"{active_player}-{Zone.INKWELL}",
                    EdgeType.CAN_INK,
                    f"i:{card_name}"
                )


def _add_play_action_edges(state: GameStateProtocol, active_player: str):
    """Add can_play edges for all playable cards in hand."""
    hand = state.get_cards_in_zone(active_player, Zone.HAND)
    for card_name in hand:
        if can_play_card(state, active_player, card_name):
            node_id = _find_card_in_zone_node(state, card_name, Zone.HAND, active_player)
            if node_id:
                state.add_action_edge(
                    node_id,
                    Zone.PLAY,
                    EdgeType.CAN_PLAY,
                    f"p:{card_name}"
                )


def _add_sing_action_edges(state: GameStateProtocol, active_player: str):
    """Add can_sing and can_be_sung edges for all songs that can be sung."""
    hand = state.get_cards_in_zone(active_player, Zone.HAND)
    for card_name in hand:
        card = get_card(card_name)
        if card and "Song" in card.card_type():
            singers = get_available_singers(state, active_player, card_name)
            node_id = _find_card_in_zone_node(state, card_name, Zone.HAND, active_player)

            if node_id and singers:
                # Add can_sing edges from each singer to the song (informational)
                for singer_id in singers:
                    state.add_action_edge(
                        singer_id,
                        node_id,
                        EdgeType.CAN_SING
                    )

                # Check if song can be sung
                can_be_sung = False
                sing_together_value = _get_sing_together_value(card)

                if sing_together_value:
                    # Sing Together: check if total cost of singers >= value
                    total_cost = sum(
                        state.get_card_state(singer_id).get("cost", 0)
                        for singer_id in singers
                    )
                    can_be_sung = total_cost >= sing_together_value
                else:
                    # Regular song: just need at least one singer
                    can_be_sung = len(singers) > 0

                # Add can_be_sung edge if valid
                if can_be_sung:
                    state.add_action_edge(
                        node_id,
                        Zone.PLAY,
                        EdgeType.CAN_BE_SUNG,
                        f"s:{card_name}"
                    )


def _add_quest_action_edges(state: GameStateProtocol, active_player: str):
    """Add can_quest edges for all characters that can quest."""
    for instance_id in state.get_cards_in_play(active_player):
        if can_quest(state, active_player, instance_id):
            lore_zone = f"{active_player}-lore"
            state.add_action_edge(
                instance_id,
                lore_zone,
                EdgeType.CAN_QUEST,
                f"q:{instance_id}"
            )


def _add_challenge_action_edges(state: GameStateProtocol, active_player: str):
    """Add can_challenge edges for all valid attacker/defender pairs."""
    opponent = get_opponent(active_player)
    opponent_chars = state.get_cards_in_play(opponent)

    for attacker_id in state.get_cards_in_play(active_player):
        for defender_id in opponent_chars:
            if can_challenge(state, active_player, attacker_id, defender_id):
                state.add_action_edge(
                    attacker_id,
                    defender_id,
                    EdgeType.CAN_CHALLENGE,
                    f"c:{attacker_id} {defender_id}"
                )


def _add_target_action_edges(state: GameStateProtocol, active_player: str):
    """
    Add action edges for songs and bag abilities.

    Songs: If song requires target, add can_target edges from song to valid targets.

    Bag abilities: Only add can_accept/can_decline edges. Target edges are added
    by the parser when user attempts to resolve ability without providing params.
    The incomplete log line (b:ability-name) is the context, not internal state.
    """
    # Handle songs in hand
    hand = state.get_cards_in_zone(active_player, Zone.HAND)

    for card_name in hand:
        card = get_card(card_name)
        if not card or "Song" not in card.card_type():
            continue

        # Check if this song can be sung
        singers = get_available_singers(state, active_player, card_name)
        if not singers:
            continue

        # Check if this song requires a target
        abilities = CARD_ABILITIES.get(card_name, {})
        on_play_abilities = abilities.get("on_play", {})

        for ability_name, ability_config in on_play_abilities.items():
            if not ability_config.get("requires_params"):
                continue

            # Find the song card node
            song_node_id = _find_card_in_zone_node(state, card_name, Zone.HAND, active_player)
            if not song_node_id:
                continue

            # Get targeting filter from ability config
            can_target_fn = ability_config.get("can_target")

            # Get all potential targets (all cards in play)
            all_cards_in_play = state.get_cards_in_play()

            for target_id in all_cards_in_play:
                # Use targeting rule if provided, otherwise allow any character
                if can_target_fn:
                    if not can_target_fn(state, active_player, None, target_id):
                        continue
                else:
                    # Default: any character in play
                    if state.G.nodes.get(target_id, {}).get("type") not in ["character", "item"]:
                        continue

                # Add can_target edge from song to each valid target
                state.add_action_edge(
                    song_node_id,
                    target_id,
                    EdgeType.CAN_TARGET,
                    f"s:{card_name}:<singer> target:{target_id}"
                )

    # Handle triggered abilities in bag
    ability_nodes = [
        node for node in state.G.nodes()
        if state.G.nodes[node].get("type") == "ability"
    ]

    for ability_node in ability_nodes:
        ability_data = state.G.nodes[ability_node]
        ability_name = ability_data.get("ability")
        player_id = ability_data.get("player")
        source_id = ability_data.get("source")

        # Only add edges for active player's abilities
        if player_id != active_player:
            continue

        # Get ability info
        ability_info = get_ability_info(ability_name)
        if not ability_info:
            continue

        is_optional = ability_info.get("optional", False)

        # Bag abilities only show accept/decline edges
        # If they need targets, they'll fail when invoked and add can_target edges themselves
        if is_optional:
            state.add_action_edge(
                ability_node,
                ability_node,
                EdgeType.CAN_DECLINE,
                f"b:{ability_name} decline"
            )

        # Add accept edge - ability will handle targeting if needed when invoked
        state.add_action_edge(
            ability_node,
            source_id,
            EdgeType.CAN_ACCEPT,
            f"b:{ability_name}"
        )


def _add_pass_action_edge(state: GameStateProtocol, active_player: str):
    """Add can_pass edge - player can always end their turn during normal play."""
    # Player can always pass during their turn (when no bag triggers are pending)
    # Player nodes are just "p1", "p2", not "player:p1"
    turn_node = "turn"

    state.add_action_edge(
        active_player,  # Just "p1" or "p2"
        turn_node,
        EdgeType.CAN_PASS,
        "pass"
    )
