"""Card abilities and effects."""

# Ability implementations and configurations
from .implementations import ABILITIES
from .card_configs import CARD_ABILITIES

# Resolution functions
from .resolution import (
    resolve_card_effect,
    resolve_ability,
    get_triggered_abilities,
    is_ability_optional,
    get_ability_info,
)

# Common helper functions
from .common import (
    grant_drops,
    draw_card,
    gain_lore,
    ink_card_from_play,
    bounce_to_hand,
    banish_card,
)

__all__ = [
    # Registries
    'ABILITIES',
    'CARD_ABILITIES',
    # Resolution functions
    'resolve_card_effect',
    'resolve_ability',
    'get_triggered_abilities',
    'is_ability_optional',
    'get_ability_info',
    # Helper functions
    'grant_drops',
    'draw_card',
    'gain_lore',
    'ink_card_from_play',
    'bounce_to_hand',
    'banish_card',
]
