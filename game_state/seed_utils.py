"""
Seed utilities for deck shuffling and hand construction.

Supports two seed formats:
1. Integer seed (legacy): Simple random shuffle
2. Hand-spec seed (new): xxxxxxx.xxxxxxx.yy format for deterministic hands
"""

from collections import Counter
import random


def parse_hand_seed(seed_str):
    """
    Parse new seed format: xxxxxxx.xxxxxxx.yy

    Format:
    - First 7 chars (0-9a-z): p1's starting hand (deck positions)
    - Second 7 chars (0-9a-z): p2's starting hand (deck positions)
    - Last 2 chars: random suffix for shuffling remainder

    Character mapping:
    - '0'-'9' → positions 0-9
    - 'a'-'z' → positions 10-35

    Args:
        seed_str: Seed string to parse

    Returns:
        dict with 'p1_hand', 'p2_hand' (lists of card indices), and 'shuffle_seed'
        Returns None if seed is not in the expected format (backward compatibility)
    """
    # Check format: 7 chars . 7 chars . 2 chars
    parts = seed_str.split('.')
    if len(parts) != 3:
        return None

    p1_spec, p2_spec, suffix = parts
    if len(p1_spec) != 7 or len(p2_spec) != 7 or len(suffix) != 2:
        return None

    def char_to_index(c):
        """Convert 0-9a-z to deck position (0-35)"""
        if '0' <= c <= '9':
            return ord(c) - ord('0')
        elif 'a' <= c <= 'z':
            return ord(c) - ord('a') + 10
        else:
            return None  # Invalid character

    # Parse p1 hand
    p1_hand = []
    for c in p1_spec:
        idx = char_to_index(c)
        if idx is None:
            return None  # Invalid format
        p1_hand.append(idx)

    # Parse p2 hand
    p2_hand = []
    for c in p2_spec:
        idx = char_to_index(c)
        if idx is None:
            return None  # Invalid format
        p2_hand.append(idx)

    return {
        'p1_hand': p1_hand,
        'p2_hand': p2_hand,
        'shuffle_seed': seed_str  # Use full string as shuffle seed
    }


def apply_seed_to_decks(decks, seed):
    """
    Apply seed to decks - either shuffle (integer) or construct hands (string format).

    Args:
        decks: Dict of player_id -> decklist (list of card names with duplicates)
        seed: Integer seed or string in format xxxxxxx.xxxxxxx.yy

    Returns:
        Dict of player_id -> shuffled decklist (hand cards first, then remainder)
        Returns None if hand-spec seed is invalid (falls back to caller handling)
    """
    # Try parsing as hand-spec seed
    if isinstance(seed, str):
        hand_spec = parse_hand_seed(seed)
        if hand_spec:
            return _apply_hand_spec_seed(decks, hand_spec)

        # Try converting numeric string to int (e.g., '5' -> 5)
        try:
            seed = int(seed)
        except ValueError:
            pass  # Keep as string if not numeric

    # Fall back to integer seed shuffle
    # Shuffle in explicit order (p1, then p2) to ensure deterministic results
    # regardless of dict iteration order
    rng = random.Random(seed)
    shuffled_decks = {}

    # Shuffle p1 first
    if 'p1' in decks:
        p1_copy = decks['p1'].copy()
        rng.shuffle(p1_copy)
        shuffled_decks['p1'] = p1_copy

    # Then shuffle p2
    if 'p2' in decks:
        p2_copy = decks['p2'].copy()
        rng.shuffle(p2_copy)
        shuffled_decks['p2'] = p2_copy

    return shuffled_decks


def _apply_hand_spec_seed(decks, hand_spec):
    """
    Apply hand specification seed to decks.

    Builds starting hands from deck positions, validates card counts,
    and shuffles the remainder.

    Returns None if validation fails (invalid indices or insufficient cards).
    """
    rng = random.Random(hand_spec['shuffle_seed'])
    shuffled_decks = {}

    for player_id, decklist in decks.items():
        # Get hand indices for this player
        hand_indices = hand_spec.get(f'{player_id}_hand', [])

        # Build a list of unique card names from the decklist (order preserved)
        unique_cards = []
        seen = set()
        for card in decklist:
            if card not in seen:
                unique_cards.append(card)
                seen.add(card)

        # Build hand by pulling cards from decklist
        hand = []
        remaining_deck = decklist.copy()

        for idx in hand_indices:
            # Validate index
            if idx >= len(unique_cards):
                # Invalid index - return None to signal fallback
                return None

            card_name = unique_cards[idx]

            # Check if this card is still in remaining_deck
            if card_name in remaining_deck:
                hand.append(card_name)
                remaining_deck.remove(card_name)  # Remove one instance
            else:
                # Not enough copies - return None to signal fallback
                return None

        # Shuffle the remaining cards
        rng.shuffle(remaining_deck)

        # Combine: hand first, then shuffled remainder
        shuffled_decks[player_id] = hand + remaining_deck

    return shuffled_decks
