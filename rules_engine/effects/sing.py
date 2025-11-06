"""
Song execution logic.

Songs can be played by "singing" them with a character.
Requirements:
- Singer must be in play
- Singer must be "dry" (entered a previous turn)
- Singer's cost must be >= song's cost
"""

from constants import Zone
from rules_engine.cards.card_lookup import get_card
import re


def can_sing_song(state, song_name, singer_id):
    """
    Check if a character can sing a specific song.

    Args:
        state: Game state
        song_name: Name of the song card
        singer_id: Instance ID of the singing character

    Returns:
        tuple: (bool: can_sing, str: reason if False)
    """
    # Check singer exists
    singer_state = state.get_card_state(singer_id)
    if not singer_state:
        return False, f"Singer {singer_id} not in play"

    # Check singer is "dry" (entered a previous turn)
    current_turn = state.get_turn()
    entered_turn = singer_state.get("entered_turn", current_turn)

    if entered_turn == current_turn:
        return False, f"{singer_id} is wet (entered this turn)"

    # Check if this is a Sing Together song
    card = get_card(song_name)
    if card:
        text = card.text()
        if re.search(r"Sing Together \d+", text):
            # Sing Together: any dry character can participate
            return True, ""

    # Regular song: check singer cost >= song cost
    singer_cost = singer_state.get("cost", 0)
    song_cost = card.cost() if card else 0

    if singer_cost < song_cost:
        return False, f"{singer_id} (cost {singer_cost}) cannot sing {song_name} (cost {song_cost})"

    return True, ""


def execute_sing(state, player_id, song_name, singer_ids, params=None):
    """
    Execute a song action.

    Args:
        state: Game state
        player_id: Player singing the song
        song_name: Name of the song card
        singer_ids: Instance ID(s) of singing character(s) - can be a string or list
        params: Optional parameters for the song's ability

    Returns:
        bool: True if song was successfully sung
    """
    # Normalize singer_ids to list
    if isinstance(singer_ids, str):
        singer_ids = [singer_ids]

    # Validate all singers can sing this song
    for singer_id in singer_ids:
        can_sing, reason = can_sing_song(state, song_name, singer_id)
        if not can_sing:
            print(f"Cannot sing {song_name}: {reason}")
            return False

        # Verify singer is owned by player
        singer_state = state.get_card_state(singer_id)
        if singer_state.get("owner") != player_id:
            print(f"Error: Player {player_id} doesn't control singer {singer_id}")
            return False

    # For Sing Together, validate total cost
    card = get_card(song_name)
    if card:
        text = card.text()
        match = re.search(r"Sing Together (\d+)", text)
        if match:
            required_cost = int(match.group(1))
            total_cost = sum(state.get_card_state(sid).get("cost", 0) for sid in singer_ids)
            if total_cost < required_cost:
                print(f"Cannot sing together: total cost {total_cost} < required {required_cost}")
                return False

    # Remove song from hand and preserve instance_id
    success, instance_id = state.remove_card_from_zone(player_id, Zone.HAND, song_name)
    if not success:
        print(f"Warning: {song_name} not found in hand")

    # Put song in discard with same instance_id
    state.add_card_to_zone(player_id, Zone.DISCARD, song_name, instance_id=instance_id)

    # Exert all singers
    for singer_id in singer_ids:
        state.exert_card(singer_id)

    # Effect resolution is handled by the parser after execute_sing returns
    return True


def get_available_singers(state, player_id, song_name):
    """
    Get list of characters that can sing a specific song.

    Args:
        state: Game state
        player_id: Player who would sing
        song_name: Name of the song

    Returns:
        list: List of instance IDs that can sing this song
    """
    singers = []

    for card_id in state.get_cards_in_play(player_id):
        can_sing, _ = can_sing_song(state, song_name, card_id)
        if can_sing:
            singers.append(card_id)

    return singers
