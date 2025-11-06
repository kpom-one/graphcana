"""
Lorcana Rules Engine

Functional rules system for:
- Validating game actions (conditions)
- Executing game actions (effects)
- Querying game state (queries)
"""

from .cards.card_lookup import get_card, load_card_database
from . import conditions
from . import effects
from . import queries

__all__ = [
    'get_card',
    'load_card_database'
]
