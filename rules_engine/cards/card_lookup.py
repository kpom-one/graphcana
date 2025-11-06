"""
Card database lookup functions.

Loads and queries cards.json for card properties.
"""

import json
import re
from pathlib import Path
from functools import lru_cache


# Global card database cache
_CARD_DB = None
FILEPATH = "cards.json"

def _load_card_database():
    """Load card database from JSON file."""
    global _CARD_DB

    if _CARD_DB is not None:
        return _CARD_DB

    # cards.json is adjacent to this file
    path = Path(__file__).parent / FILEPATH

    with open(path, 'r') as f:
        cards = json.load(f)

    _CARD_DB = {}
    for card in cards:
        name_key = normalize_card_name(card['name'], card.get('version'))
        _CARD_DB[name_key] = Card(card)

    return _CARD_DB

def get_card(normalized_name):
    db = _load_card_database()
    return db.get(normalized_name)


def load_card_database():
    """Public function to load the card database (for initialization)."""
    _load_card_database()

def normalize_card_name(name, version=None):
    """Convert card name to normalized lookup key."""
    # Handle "Card Name - Subtitle" format from decklists
    # Replace " - " separator with just "-" to avoid triple dashes
    name = name.replace(' - ', '-')

    # Convert to lowercase, replace spaces with hyphens, strip all non-alphanumeric except hyphens
    name = name.lower().replace(' ', '-')
    key = re.sub(r'[^a-z0-9-]', '', name)

    if version:
        version_normalized = version.lower().replace(' ', '-')
        version_key = re.sub(r'[^a-z0-9-]', '', version_normalized)
        key = f"{key}-{version_key}"
    return key


class Card:
    def __init__(self, card):
        """Initialize Card with card data dict."""
        self.card = card

    def cost(self):
        """Get card cost."""
        return self.card.get('cost', 0)

    def keywords(self):
        """Get card keywords list."""
        return self.card.get('keywords', [])

    def lore(self):
        """Get card lore value."""
        return self.card.get('lore', 0)

    def strength(self):
        """Get card strength."""
        return self.card.get('strength', 0)

    def willpower(self):
        """Get card willpower."""
        return self.card.get('willpower', 0)

    def card_type(self):
        """Get card type list (e.g., ['Character'], ['Action', 'Song'])."""
        return self.card.get('type', [])

    def text(self):
        """Get card text."""
        return self.card.get('text', '')

    def image(self):
        """Get card image URL (large resolution for better quality)."""
        return self.card.get('image_uris', {}).get('digital', {}).get('large', "")

    def inkable(self):
        """Check if card is inkable."""
        return self.card.get('inkwell', False)

    def get(self, key, default=None):
        """Get raw card data by key (for backward compatibility during migration)."""
        return self.card.get(key, default)
