"""
Action parsers for log format.

Each parser function takes (state, active_player, rest_of_line, line_number)
and returns bool (success/failure).
"""

import sys
from rules_engine.effects import (
    execute_ink,
    execute_play,
    execute_quest,
    execute_challenge,
)
from rules_engine.effects.sing import execute_sing
from rules_engine.abilities import resolve_card_effect, resolve_ability, is_ability_optional
from rules_engine.queries import get_opponent


def parse_params(parts):
    """Parse param:value pairs from action parts."""
    params = {}
    for part in parts:
        if ":" in part:
            key, value = part.split(":", 1)
            params[key] = value
    return params


def log_error(action_type, details, state, player):
    """Log a formatted error message."""
    print(f"\n{'=' * 60}", file=sys.stderr)
    print(f"ERROR: Failed to {action_type}", file=sys.stderr)
    print(f"Details: {details}", file=sys.stderr)
    print(f"Player: {player}, Turn: {state.get_turn()}", file=sys.stderr)
    print(f"{'=' * 60}\n", file=sys.stderr)


def parse_ink_action(state, active_player, rest, line_number):
    """Parse i:card-name"""
    card_name = rest
    success = execute_ink(state, active_player, card_name)

    if not success:
        print(f"\n{'=' * 60}", file=sys.stderr)
        print(f"ERROR: Failed to ink '{card_name}'", file=sys.stderr)
        print(f"Player: {active_player}, Turn: {state.get_turn()}", file=sys.stderr)
        print(f"Hand: {state.get_cards_in_zone(active_player, 'hand')}", file=sys.stderr)
        print(f"Drops available: {state.get_player_drops_available(active_player)}", file=sys.stderr)
        print(f"{'=' * 60}\n", file=sys.stderr)

    return success


def parse_play_action(state, active_player, rest, line_number):
    """Parse p:card-name [param:value]"""
    parts = rest.split()
    card_name = parts[0]
    params = parse_params(parts[1:])

    success = execute_play(state, active_player, card_name, line_number, params)

    if not success:
        # Failed to play - could be missing params for Action/Song targeting
        # Check if this is an Action/Song that needs targeting
        from rules_engine.cards.card_lookup import get_card
        from rules_engine.abilities import get_ability_info
        from constants import EdgeType

        card = get_card(card_name)
        if card and ("Action" in card.card_type() or "Song" in card.card_type()):
            # Action/Song with incomplete params
            # The action node is now in play (limbo state) - add targeting edges from it

            # Find the action node in play
            action_node = None
            for instance_id in state.get_cards_in_play(active_player):
                card_state = state.get_card_state(instance_id)
                if card_state and card_state.get("card_name") == card_name:
                    action_node = instance_id
                    break

            if action_node:
                # Get targeting rules from ability config
                ability_info = get_ability_info(card_name)
                can_target_fn = ability_info.get("can_target") if ability_info else None

                if can_target_fn:
                    # Clear ALL action edges - incomplete action requires targeting
                    # Only the targeting edges should be present
                    state.clear_action_edges()

                    # Add can_target edges from action node to valid targets
                    all_cards_in_play = state.get_cards_in_play()
                    for target_id in all_cards_in_play:
                        if can_target_fn(state, active_player, action_node, target_id):
                            # Add targeting edge with + syntax for appending to log line
                            state.add_action_edge(
                                action_node,
                                target_id,
                                EdgeType.CAN_TARGET,
                                f"+ target:{target_id}"
                            )

                    # Successfully added targeting edges
                    # DON'T call update_action_edges() - would clear the can_target edges!
                    return False

        # Not an Action/Song or couldn't add targeting edges - this is a real error
        print(f"\n{'=' * 60}", file=sys.stderr)
        print(f"ERROR: Failed to play '{card_name}'", file=sys.stderr)
        print(f"Player: {active_player}, Turn: {state.get_turn()}", file=sys.stderr)
        print(f"Hand: {state.get_cards_in_zone(active_player, 'hand')}", file=sys.stderr)
        print(f"Ink available: {state.get_player_ink_available(active_player)}", file=sys.stderr)
        print(f"Ink total: {state.get_player_ink_total(active_player)}", file=sys.stderr)
        print(f"{'=' * 60}\n", file=sys.stderr)

    return success


def parse_quest_action(state, active_player, rest, line_number):
    """Parse q:card-name or q:instance-id"""
    card_identifier = rest

    # If identifier contains a dot, it's already an instance ID
    if '.' in card_identifier:
        instance_id = card_identifier
    else:
        # Legacy format: card name, need to look up instance ID
        instance_id = state.find_card_by_name(card_identifier, active_player)

    if instance_id:
        success = execute_quest(state, active_player, instance_id)
        if not success:
            print(f"\n{'=' * 60}", file=sys.stderr)
            print(f"ERROR: Failed to quest with '{card_identifier}'", file=sys.stderr)
            print(f"Player: {active_player}, Turn: {state.get_turn()}", file=sys.stderr)
            print(f"Instance ID: {instance_id}", file=sys.stderr)
            card_state = state.get_card_state(instance_id)
            if card_state:
                print(f"Exerted: {card_state.get('exerted')}, Entered turn: {card_state.get('entered_turn')}", file=sys.stderr)
            print(f"{'=' * 60}\n", file=sys.stderr)
        return success
    else:
        print(f"\n{'=' * 60}", file=sys.stderr)
        print(f"ERROR: Could not find '{card_identifier}' in play for quest", file=sys.stderr)
        print(f"Player: {active_player}, Turn: {state.get_turn()}", file=sys.stderr)
        print(f"{'=' * 60}\n", file=sys.stderr)
        return False


def parse_challenge_action(state, active_player, rest, line_number):
    """Parse c:attacker defender (supports both card names and instance IDs)"""
    parts = rest.split()
    if len(parts) < 2:
        log_error("challenge", "Invalid format, expected: c:attacker defender", state, active_player)
        return False

    attacker_identifier = parts[0]
    defender_identifier = parts[1]

    # If identifier contains a dot, it's already an instance ID
    if '.' in attacker_identifier:
        attacker_id = attacker_identifier
    else:
        attacker_id = state.find_card_by_name(attacker_identifier, active_player)

    opponent = get_opponent(active_player)

    if '.' in defender_identifier:
        defender_id = defender_identifier
    else:
        defender_id = state.find_card_by_name(defender_identifier, opponent)

    if attacker_id and defender_id:
        success = execute_challenge(state, active_player, attacker_id, defender_id)
        if not success:
            print(f"\n{'=' * 60}", file=sys.stderr)
            print(f"ERROR: Failed challenge '{attacker_identifier}' vs '{defender_identifier}'", file=sys.stderr)
            print(f"Player: {active_player}, Turn: {state.get_turn()}", file=sys.stderr)
            print(f"Attacker ID: {attacker_id}, Defender ID: {defender_id}", file=sys.stderr)
            print(f"{'=' * 60}\n", file=sys.stderr)
        return success
    else:
        print(f"\n{'=' * 60}", file=sys.stderr)
        print(f"ERROR: Could not find cards for challenge '{attacker_identifier}' vs '{defender_identifier}'", file=sys.stderr)
        print(f"Player: {active_player}, Turn: {state.get_turn()}", file=sys.stderr)
        print(f"Attacker ID: {attacker_id}, Defender ID: {defender_id}", file=sys.stderr)
        print(f"{'=' * 60}\n", file=sys.stderr)
        return False


def parse_sing_action(state, active_player, rest, line_number):
    """Parse s:song-name:singer1[:singer2:singer3...] [params]"""
    parts = rest.split()

    if len(parts) < 1:
        print(f"\n{'=' * 60}", file=sys.stderr)
        print(f"ERROR: Invalid sing format", file=sys.stderr)
        print(f"Expected: s:<song-name>:<singer-instance-id>[:<singer2>...] [params]", file=sys.stderr)
        print(f"{'=' * 60}\n", file=sys.stderr)
        return False

    first_part = parts[0]
    if ":" not in first_part:
        print(f"\n{'=' * 60}", file=sys.stderr)
        print(f"ERROR: Sing command missing singer ID", file=sys.stderr)
        print(f"Expected: s:<song-name>:<singer-instance-id>[:<singer2>...] [params]", file=sys.stderr)
        print(f"{'=' * 60}\n", file=sys.stderr)
        return False

    # Split by colon: song-name:singer1:singer2:singer3
    colon_parts = first_part.split(":")
    song_name = colon_parts[0]
    singer_ids = colon_parts[1:]  # Can be multiple singers for Sing Together

    params = parse_params(parts[1:])

    success = execute_sing(state, active_player, song_name, singer_ids, params)
    if not success:
        print(f"\n{'=' * 60}", file=sys.stderr)
        print(f"ERROR: Failed to sing '{song_name}' with singers {singer_ids}", file=sys.stderr)
        print(f"Player: {active_player}, Turn: {state.get_turn()}", file=sys.stderr)
        print(f"{'=' * 60}\n", file=sys.stderr)
        return False

    # Resolve song's ability with params (use first singer as source for compatibility)
    resolve_card_effect(state, active_player, song_name, singer_ids[0], params)
    return True


def parse_bag_action(state, active_player, rest, line_number):
    """Parse b:<ability-name> [param:value] [decline]"""
    parts = rest.split()

    if len(parts) < 1:
        print(f"\n{'=' * 60}", file=sys.stderr)
        print(f"ERROR: Invalid bag resolution format", file=sys.stderr)
        print(f"Expected: b:<ability-name> [param:value] [decline]", file=sys.stderr)
        print(f"{'=' * 60}\n", file=sys.stderr)
        return False

    ability_name = parts[0]

    # Find trigger in bag (don't remove yet)
    trigger = state.find_trigger_in_bag(ability_name)

    if not trigger:
        print(f"\n{'=' * 60}", file=sys.stderr)
        print(f"ERROR: Could not find ability '{ability_name}' in bag", file=sys.stderr)
        bag = state.get_bag_triggers()
        print(f"Bag contents: {[t['ability'] for t in bag]}", file=sys.stderr)
        print(f"{'=' * 60}\n", file=sys.stderr)
        return False

    # Check if declining
    is_declining = "decline" in parts[1:]

    if is_declining:
        # Check if ability is optional
        if not is_ability_optional(ability_name):
            print(f"\n{'=' * 60}", file=sys.stderr)
            print(f"ERROR: Cannot decline '{ability_name}' - ability is not optional", file=sys.stderr)
            print(f"{'=' * 60}\n", file=sys.stderr)
            return False
        # Declined - remove from bag
        state.remove_trigger_from_bag(ability_name)
        return True

    # Handle resolve
    player_id = trigger.get("player")
    source_id = trigger.get("source")
    params = parse_params(parts[1:])

    success = resolve_ability(state, ability_name, player_id, source_id, params)
    if not success:
        # Failed to resolve (missing params) - leave in bag and show what targets are needed
        # The incomplete log line (b:ability-name without target) is the context
        from rules_engine.abilities.resolution import add_targeting_edges_for_ability

        # Let the rules engine handle adding can_target edges
        if not add_targeting_edges_for_ability(state, ability_name, player_id, source_id):
            print(f"ERROR: Unable to add targeting edges for '{ability_name}'", file=sys.stderr)
            return False

        # DON'T call update_action_edges() - it would clear the can_target edges we just added!
        # These edges are the result of the incomplete log line attempt.
        return False

    # Success - remove from bag
    state.remove_trigger_from_bag(ability_name)
    return True
