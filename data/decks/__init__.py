"""
Deck loading utilities.

Loads decks from the database for game replay.
"""

import sys
from pathlib import Path
from rules_engine.cards.card_lookup import normalize_card_name

# Import database module directly to avoid circular imports
# __file__ is data/decks/__init__.py, so go up two levels to project root
_project_root = Path(__file__).parent.parent.parent
_database_path = _project_root / "server" / "database.py"

# Import database module (not through server package to avoid circular import)
import importlib.util
spec = importlib.util.spec_from_file_location("database", _database_path)
db = importlib.util.module_from_spec(spec)
spec.loader.exec_module(db)


def get_deck(deck_name):
    """
    Load a deck by name from the database and return a list of normalized card names.

    Args:
        deck_name: Name of the deck (with or without .dek extension)

    Returns:
        List of normalized card names (expanded by count)
        Example: ["basil-practiced-detective", "basil-practiced-detective", ...]

    Raises:
        FileNotFoundError: If deck not found in database
    """
    # Remove .dek extension if present (database stores without it)
    if deck_name.endswith('.dek'):
        deck_name = deck_name[:-4]

    # Load from database
    deck_data = db.load_deck(deck_name)

    if not deck_data:
        raise FileNotFoundError(f"Deck not found: {deck_name}")

    # Parse the deck content (newline-delimited)
    cards = []
    for line in deck_data['cards_content'].split('\n'):
        line = line.strip()

        # Skip empty lines and comments
        if not line or line.startswith('#'):
            continue

        # Parse "3 Card Name" format
        parts = line.split(None, 1)  # Split on first whitespace
        if len(parts) == 2:
            count = int(parts[0])
            card_name_raw = parts[1]

            # Normalize card name for lookup
            normalized = normalize_card_name(card_name_raw)

            # Add this card 'count' times (expanded list)
            for _ in range(count):
                cards.append(normalized)

    return cards
