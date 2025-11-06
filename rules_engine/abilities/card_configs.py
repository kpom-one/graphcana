"""
Card ability configurations.

This is the "when/how" - trigger configuration, targeting rules, and metadata.
This file is pure data (dicts with references to targeting functions).

Structure:
- Actions/Songs: Direct entries with targeting config
- Characters: Nested entries with on_play/static_ability sections
"""

from constants import Keyword, Condition
from .targeting_rules import (
    ANY_CHARACTER,
    ANY_PLAYER,
    YOUR_CHARACTER_INCLUDING_SELF,
    OPPONENT_CHARACTER,
    CARD_IN_YOUR_HAND,
    YOUR_OTHER_CHARACTERS,
    OTHER_CHARACTER,
    CHARACTER_IN_HAND_COST_2,
)


# ============================================================
# CARD_ABILITIES - Trigger configuration and metadata
# ============================================================

CARD_ABILITIES = {
    # ============================================================
    # Keyword Abilities
    # Triggered abilities that come from keywords (Support, etc.)
    # ============================================================

    "support": {
        "optional": True,
        "requires_params": True,
        "param_options": ["target:<instance-id> (any other character in play)"],
        "can_target": OTHER_CHARACTER,
    },

    # ============================================================
    # Actions/Songs
    # Execute immediately when played (never optional)
    # ============================================================

    "sail-the-azurite-sea": {},

    "strength-of-a-raging-fire": {
        "requires_params": True,
        "param_options": ["target:<instance-id> (deal damage to chosen character)"],
        "can_target": ANY_CHARACTER,
    },

    "second-star-to-the-right": {
        "requires_params": True,
        "param_options": ["target:<player-id> (chosen player draws 5 cards)"],
        "can_target": ANY_PLAYER,
    },

    "fire-the-cannons": {
        "requires_params": True,
        "param_options": ["target:<instance-id> (deal 2 damage to chosen character)"],
        "can_target": ANY_CHARACTER,
    },

    "hypnotic-strength": {
        "requires_params": True,
        "param_options": ["target:<instance-id> (character to give Challenger +2)"],
        "can_target": ANY_CHARACTER,
    },

    # ============================================================
    # Characters - On-Play Abilities
    # Trigger when character enters play, added to bag
    # ============================================================

    "genie-wish-fulfilled": {
        "on_play": {
            "what-happens-now": {
                "optional": False,
            }
        }
    },

    "mulan-disguised-soldier": {
        "on_play": {
            "where-do-i-sign-in": {
                "optional": True,
                "requires_params": True,
                "param_options": ["target:<instance-id> (card from your hand to discard)"],
                "can_target": CARD_IN_YOUR_HAND,
            }
        }
    },

    "doc-bold-knight": {
        "on_play": {
            "drastic-measures": {
                "optional": True,
                "requires_params": False,
            }
        }
    },

    "madam-mim-elephant": {
        "on_play": {
            "a-little-game": {
                "optional": False,
                "requires_params": True,
                "param_options": ["target:<instance-id> (choose your character - banish if self, bounce if other)"],
                "can_target": YOUR_CHARACTER_INCLUDING_SELF,
            }
        }
    },

    "hades-infernal-schemer": {
        "on_play": {
            "is-there-a-downside-to-this": {
                "optional": True,
                "requires_params": True,
                "param_options": ["target:<instance-id> (opponent's character to put in inkwell)"],
                "can_target": OPPONENT_CHARACTER,
            }
        }
    },

    "giant-cobra-ghostly-serpent": {
        "on_play": {
            "mysterious-advantage": {
                "optional": True,
                "requires_params": True,
                "param_options": ["target:<instance-id> (card from your hand to discard)"],
                "can_target": CARD_IN_YOUR_HAND,
            }
        }
    },

    "lady-family-dog": {
        "on_play": {
            "someone-to-care-for": {
                "optional": True,
                "requires_params": True,
                "param_options": [
                    "target:<instance-id> (character with cost 2 or less from your hand)"
                ],
                "can_target": CHARACTER_IN_HAND_COST_2,
            }
        }
    },

    "elsa-spirit-of-winter": {
        "on_play": {
            "deep-freeze": {
                "optional": False,
                "requires_params": True,
                "param_options": ["target:<instance-id> target2:<instance-id> (up to 2 characters to exert)"],
                "can_target": ANY_CHARACTER,
            }
        }
    },

    "tipo-growing-son": {
        "on_play": {
            "measure-me-again": {
                "optional": True,
                "requires_params": True,
                "param_options": ["target:<instance-id> (card from your hand to put into inkwell)"],
                "can_target": CARD_IN_YOUR_HAND,
            }
        }
    },

    "elsa-the-fifth-spirit": {
        "on_play": {
            "crystallize": {
                "optional": False,
                "requires_params": True,
                "param_options": ["target:<instance-id> (opposing character to exert)"],
                "can_target": OPPONENT_CHARACTER,
            }
        }
    },

    "rhino-one-sixteenth-wolf": {
        "on_play": {
            "tiny-howl": {
                "optional": False,
                "requires_params": True,
                "param_options": ["target:<instance-id> (opposing character gets -1 strength)"],
                "can_target": OPPONENT_CHARACTER,
            }
        }
    },

    # ============================================================
    # Characters - On-Quest Abilities
    # Trigger when character quests, added to bag
    # ============================================================

    "daisy-duck-donalds-date": {
        "on_quest": {
            "big-prize": {
                "optional": False,
                "requires_params": False,
            }
        }
    },

    # ============================================================
    # Characters - Static Abilities
    # Always-on effects that create persistent modifiers
    # ============================================================

    "happy-lively-knight": {
        "static_ability": {
            "burst-of-speed": {
                "modifications": {"keywords": [Keyword.EVASIVE]},
                "condition": Condition.DURING_YOUR_TURN,
            }
        }
    },

    "madam-mim-tiny-adversary": {
        "static_ability": {
            "zim-zabberim-zim": {
                "modifications": {"challenger": 1},
                "condition": Condition.ALWAYS,
                "target_selector": YOUR_OTHER_CHARACTERS,
            }
        }
    },

    "nala-undaunted-lioness": {
        "static_ability": {
            "determined-diversion": {
                "modifications": {"lore": 1, "resist": 1},
                "condition": Condition.WHILE_UNDAMAGED,
            }
        }
    },

    "pluto-guard-dog": {
        "static_ability": {
            "bravo": {
                "modifications": {"strength": 4},
                "condition": Condition.WHILE_UNDAMAGED,
            }
        }
    },

    "rhino-power-hamster": {
        "static_ability": {
            "epic-ball-of-awesome": {
                "modifications": {"resist": 2},
                "condition": Condition.WHILE_UNDAMAGED,
            }
        }
    },
}
