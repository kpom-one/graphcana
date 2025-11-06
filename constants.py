"""
Constants for graph-native game state.

Centralizes magic strings to prevent typos and enable autocomplete.
"""


class Zone:
    """Zone names used in game state."""
    HAND = "hand"
    DECK = "deck"
    DISCARD = "discard"
    INKWELL = "inkwell"
    PLAY = "play"


class EdgeType:
    """Edge types in the game graph."""
    # Structural edges
    OWNED_BY = "owned_by"
    IN_ZONE = "in_zone"
    TRIGGERED = "triggered"
    FROM_SOURCE = "from_source"

    # Effect edges
    EXPIRES_WITH = "expires_with"  # Effect → turn (when to clean up)
    MODIFIES = "modifies"  # Effect → card (who gets the buff)

    # Action edges
    CAN_QUEST = "can_quest"
    CAN_CHALLENGE = "can_challenge"
    CAN_INK = "can_ink"
    CAN_PLAY = "can_play"
    CAN_SING = "can_sing"  # Character → song (who can sing it)
    CAN_BE_SUNG = "can_be_sung"  # Song → play zone (song is singable)
    CAN_TARGET = "can_target"  # Song/ability → valid target character
    CAN_DECLINE = "can_decline"  # Ability → self (for optional abilities)
    CAN_ACCEPT = "can_accept"  # Ability → source (accept optional ability)
    CAN_PASS = "can_pass"  # Player can end their turn
    CAN_START_TURN = "can_start_turn"  # Player can start next turn (after pass)
    COULD_HAVE = "could_have"  # Hand → potential card (from decklist analysis)


class NodeType:
    """Node types in the game graph."""
    TURN = "turn"
    PLAYER = "player"
    ZONE = "zone"
    CHARACTER = "character"
    ITEM = "item"
    CARD_IN_ZONE = "card_in_zone"
    ABILITY = "ability"
    STATIC_EFFECT = "static-effect"  # Continuous effects that modify cards


class Keyword:
    """Keyword abilities."""
    EVASIVE = "Evasive"
    RUSH = "Rush"
    CHALLENGER = "Challenger"
    BODYGUARD = "Bodyguard"
    RESIST = "Resist"
    SUPPORT = "Support"
    RECKLESS = "Reckless"


class Condition:
    """Timing conditions for static abilities."""
    ALWAYS = "always"  # Permanent effect
    DURING_YOUR_TURN = "during_your_turn"  # Active only during your turn
    DURING_OPPONENTS_TURN = "during_opponents_turn"  # Active only during opponent's turn
    WHILE_UNDAMAGED = "while_undamaged"  # Active only while card has no damage


class Expiration:
    """When effects expire."""
    PERMANENT = "permanent"  # Never expires
    END_OF_TURN = "end_of_turn"  # Expires at end of current turn
    END_OF_NEXT_TURN = "end_of_next_turn"  # Expires at end of next turn
    END_OF_OPPONENTS_TURN = "end_of_opponents_turn"  # Expires at end of opponent's turn
