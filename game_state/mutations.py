#!/usr/bin/env python3
"""
State mutation methods for GraphGameState.

All methods in this module modify the graph state.
"""

from typing import Optional
from constants import Zone, NodeType, EdgeType


class GraphMutations:
    """
    State mutation methods for the game state graph.

    This class handles all graph mutations without any read-only queries.
    """

    def __init__(self, state):
        """
        Initialize with reference to parent GraphGameState.

        Args:
            state: GraphGameState instance (for accessing self.G)
        """
        self.state = state

    @property
    def G(self):
        """Convenience property to access the graph."""
        return self.state.G

    # ========== Turn/Phase Mutations ==========

    def set_active_player(self, player_id: str):
        """Update active player."""
        old_active = self.G.nodes["turn"]["active_player"]
        self.G.nodes["turn"]["active_player"] = player_id

        # Update turn → player edge
        if self.G.has_edge("turn", old_active):
            self.G.remove_edge("turn", old_active)
        self.G.add_edge("turn", player_id, type="active_player")

    def set_turn(self, turn_number: int):
        """Update turn number."""
        self.G.nodes["turn"]["number"] = turn_number

    def set_phase(self, phase: str):
        """Update phase."""
        self.G.nodes["turn"]["phase"] = phase

    # ========== Resource Mutations ==========

    def add_lore(self, player_id: str, amount: int):
        """Add lore to player."""
        self.G.nodes[player_id]["lore"] += amount

    def spend_ink(self, player_id: str, amount: int) -> bool:
        """
        Spend ink for player.

        Returns True if successful, False if not enough ink.
        """
        if self.G.nodes[player_id]["ink_available"] < amount:
            return False
        self.G.nodes[player_id]["ink_available"] -= amount
        return True

    def add_ink(self, player_id: str, amount: int = 1, exerted: bool = False):
        """
        Add ink to player's pool.

        Args:
            player_id: Player to give ink
            amount: Amount of ink to add
            exerted: If True, only add to total (not available this turn)
        """
        self.G.nodes[player_id]["ink_total"] += amount
        if not exerted:
            self.G.nodes[player_id]["ink_available"] += amount

    def refill_ink(self, player_id: str):
        """Refill available ink to total."""
        self.G.nodes[player_id]["ink_available"] = self.G.nodes[player_id]["ink_total"]

    def use_drop(self, player_id: str) -> bool:
        """Use a drop. Returns True if successful."""
        if self.G.nodes[player_id]["drops_available"] <= 0:
            return False
        self.G.nodes[player_id]["drops_available"] -= 1
        return True

    def refill_drops(self, player_id: str, amount: int = 1):
        """Refill drops."""
        self.G.nodes[player_id]["drops_available"] = amount

    # ========== Zone Mutations ==========

    def move_card_between_zones(self, card_name: str, from_player: str, from_zone: str,
                                to_player: str, to_zone: str) -> bool:
        """
        Move a card from one zone to another.

        Returns True if successful.
        """
        from_zone_id = f"{from_player}-{from_zone}"
        to_zone_id = f"{to_player}-{to_zone}"

        # Find card node in source zone
        card_node = None
        for node in self.G.predecessors(from_zone_id):
            if (self.G.nodes[node].get("type") == NodeType.CARD_IN_ZONE and
                self.G.nodes[node].get("card_name") == card_name):
                card_node = node
                break

        if not card_node:
            return False

        # Remove old zone edge
        self.G.remove_edge(card_node, from_zone_id)

        # Update card properties
        self.G.nodes[card_node]["zone"] = to_zone
        self.G.nodes[card_node]["owner"] = to_player

        # Add new zone edge
        self.G.add_edge(card_node, to_zone_id, type="in_zone")

        return True

    def remove_card_from_zone(self, player_id: str, zone_name: str, card_name: str) -> tuple[bool, str | None]:
        """
        Remove a card from a zone (used when playing/inking).

        Decrements zone card_count and removes the card node if it exists.
        Returns (success, instance_id) tuple. instance_id is None if card had no instance tracking.
        """
        zone_id = f"{player_id}-{zone_name}"

        # Decrement zone card count
        if zone_id in self.G:
            current_count = self.G.nodes[zone_id].get("card_count", 0)
            if current_count > 0:
                self.G.nodes[zone_id]["card_count"] = current_count - 1
            else:
                return (False, None)  # No cards in zone

        # Find and remove matching card node (if it exists as a known card)
        for node in list(self.G.predecessors(zone_id)):
            node_data = self.G.nodes[node]
            if (node_data.get("type") == NodeType.CARD_IN_ZONE and
                node_data.get("card_name") == card_name):
                # Capture instance_id before removing node
                instance_id = node_data.get("instance_id")
                self.G.remove_node(node)
                return (True, instance_id)

        # Card was unknown (just count) - that's okay, we decremented count above
        return (True, None)

    def add_card_to_zone(self, player_id: str, zone_name: str, card_name: str, instance_id: str = None):
        """
        Add a card to a zone (used for draw, discard, bounce).

        Uses counter-based unique IDs to prevent collisions.
        Increments zone card_count.

        Args:
            player_id: Player who owns the card
            zone_name: Zone to add card to (hand, deck, discard, etc.)
            card_name: Name of the card
            instance_id: Optional unique instance ID to track card across zones
        """
        zone_id = f"{player_id}-{zone_name}"

        # Increment zone card count
        if zone_id in self.G:
            self.G.nodes[zone_id]["card_count"] = self.G.nodes[zone_id].get("card_count", 0) + 1

        # Create new card node with unique ID
        self.state._zone_card_counter += 1
        card_node_id = f"card-in-zone-{self.state._zone_card_counter}"
        node_attrs = {
            "type": NodeType.CARD_IN_ZONE,
            "card_name": card_name,
            "zone": zone_name,
            "owner": player_id
        }
        if instance_id is not None:
            node_attrs["instance_id"] = instance_id
        self.G.add_node(card_node_id, **node_attrs)
        self.G.add_edge(card_node_id, zone_id, type="in_zone")

    # ========== Board Mutations ==========

    def play_card_to_board(self, instance_id: str, card_name: str, player_id: str,
                          card_type: str, entered_turn: int, cost: int) -> str:
        """
        Add a card to play zone as character or item.

        Returns instance_id.
        """
        node_type = "character" if card_type == "Character" else "item"

        self.G.add_node(instance_id,
            type=node_type,
            card_name=card_name,
            owner=player_id,
            exerted=False,
            damage=0,
            entered_turn=entered_turn,
            cost=cost
        )

        # Edges
        self.G.add_edge(instance_id, player_id, type=EdgeType.OWNED_BY)
        self.G.add_edge(instance_id, Zone.PLAY, type=EdgeType.IN_ZONE)

        # Update index
        self.state._cards_in_play_index[(card_name, player_id)] = instance_id

        # Create static effects for keywords (rules engine handles this)
        from rules_engine.effects.keywords import apply_keyword_effects
        apply_keyword_effects(self.state, instance_id, card_name)

        # Update dynamic effect targets (e.g., Mim's "other characters you control")
        self.state.effects.update_dynamic_effects_for_card(instance_id)

        return instance_id

    def remove_card_from_play(self, instance_id: str):
        """Remove a card from play (banished)."""
        if instance_id in self.G:
            # Remove any static effects sourced from this card
            self.state.effects._remove_effects_from_source(instance_id)

            # Remove from index
            node = self.G.nodes[instance_id]
            card_name = node.get("card_name")
            owner = node.get("owner")
            if card_name and owner:
                self.state._cards_in_play_index.pop((card_name, owner), None)

            # Remove from graph
            self.G.remove_node(instance_id)

            # Update dynamic effect targets (card leaving play)
            self.state.effects.update_dynamic_effects_for_card(instance_id)

    # ========== Card State Mutations ==========

    def exert_card(self, instance_id: str):
        """Exert a card."""
        if instance_id in self.G:
            self.G.nodes[instance_id]["exerted"] = True

    def ready_card(self, instance_id: str):
        """Ready a card (unless prevented by cant_ready effect)."""
        if instance_id in self.G:
            # Check for cant_ready modification
            mods = self.state.effects.get_modifications_for_card(instance_id)
            if mods.get("cant_ready", False):
                # Card can't ready this turn
                return
            self.G.nodes[instance_id]["exerted"] = False

    def ready_all_cards(self, player_id: str):
        """Ready all cards owned by player (unless prevented by effects)."""
        for instance_id in self.state.queries.get_cards_in_play(player_id):
            self.ready_card(instance_id)

    def damage_card(self, instance_id: str, amount: int):
        """
        Deal damage to a card (primitive - no Resist applied).

        DEPRECATED: Prefer rules_engine.effects.damage.deal_damage() which
        handles Resist and other game rules. This is kept as a primitive for
        backwards compatibility.
        """
        if instance_id in self.G:
            self.G.nodes[instance_id]["damage"] = self.G.nodes[instance_id].get("damage", 0) + amount
            # Sync WHILE_UNDAMAGED effects after damage changes
            self.state.effects.sync_conditional_static_effects(instance_id)

    # ========== Bag Mutations ==========

    def add_trigger_to_bag(self, ability: str, player_id: str, source_id: str):
        """Add a triggered ability to the bag."""
        # Find next bag index
        bag_triggers = self.state.queries.get_bag_triggers()
        bag_index = len(bag_triggers)

        ability_id = f"bag-{bag_index}-{ability}"
        self.G.add_node(ability_id,
            type="ability",
            ability=ability,
            player=player_id,
            source=source_id,
        )

        # Edges
        self.G.add_edge(ability_id, player_id, type="triggered")
        if source_id and source_id in self.G:
            self.G.add_edge(ability_id, source_id, type="from_source")

    def remove_trigger_from_bag(self, ability_name: str) -> Optional[dict]:
        """
        Remove and return a trigger from bag by ability name.

        Returns dict with {ability, player, source} or None.
        """
        for node in list(self.G.nodes()):
            if (self.G.nodes[node].get("type") == "ability" and
                self.G.nodes[node].get("ability") == ability_name):
                trigger = {
                    "ability": self.G.nodes[node]["ability"],
                    "player": self.G.nodes[node]["player"],
                    "source": self.G.nodes[node]["source"]
                }
                self.G.remove_node(node)
                return trigger
        return None

    # ========== ID Generation ==========

    def get_next_instance_id(self, card_name: str, line_number: Optional[int] = None) -> str:
        """
        Generate next unique instance ID for a card.

        Uses line_number if provided, otherwise uses counter.
        """
        if line_number is not None:
            return f"{card_name}.{line_number}"
        else:
            counter = self.G.graph.get("card_instance_counter", 0)
            self.G.graph["card_instance_counter"] = counter + 1
            return f"{card_name}.{counter}"
