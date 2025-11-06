#!/usr/bin/env python3
"""
Graph-native game state implementation using NetworkX.

ARCHITECTURE:
This module uses composition to separate concerns:
- GraphGameState: Main orchestrator and public API
- GraphQueries: Read-only queries (game_state/queries.py)
- GraphMutations: State mutations (game_state/mutations.py)
- ActionEdgeManager: Action edge primitives (game_state/action_edges.py)
- StaticEffectManager: Effect system (game_state/static_effects.py)
- GraphSerializer: JSON export (game_state/serialization.py)

RULES ENGINE INTEGRATION:
Game logic lives in rules_engine/, NOT in game_state/:
- rules_engine/action_space.py: Orchestrates legal actions
- rules_engine/effects/keywords.py: Keyword effects (Challenger, Resist)
- rules_engine/effects/damage.py: Damage calculation with Resist
State layer provides primitives, rules engine decides what's legal.

GRAPH STRUCTURE:
This replaces the nested dict state with a true graph where:
- Nodes = entities (players, cards, zones, abilities, turn)
- Edges = relationships (owned_by, in_zone, can_quest, etc.)
- Properties = stored on nodes/edges

Node Types:
- turn: Game turn state
- player: Player entities (p1, p2)
- zone: Deck, hand, discard, inkwell, play
- character: Character cards in play
- item: Item cards in play
- card_in_zone: Cards in zones (deck/hand/discard/inkwell)
- ability: Triggered abilities in bag

Edge Types (Structural):
- owned_by: Card/zone → player (ownership)
- in_zone: Card → zone (location)
- triggered: Ability → player (who controls it)
- from_source: Ability → source card (what triggered it)

Edge Types (Dynamic - computed by rules engine):
- can_quest: Character → turn (if ready and dry)
- can_challenge: Character → turn (if ready and dry)
- can_ink: Hand card → inkwell (if can ink)
- can_play: Hand card → play (if can afford)
- can_sing: Song → singer (if singer is dry)
"""

import networkx as nx
from typing import Optional

from constants import Zone, NodeType

# Import submodules
from game_state.queries import GraphQueries
from game_state.mutations import GraphMutations
from game_state.action_edges import ActionEdgeManager
from game_state.static_effects import StaticEffectManager
from game_state.serialization import GraphSerializer


class GraphGameState:
    """
    Graph-native game state using NetworkX.

    This is the single source of truth - no more nested dicts!
    Uses composition to delegate functionality to specialized managers.
    """

    def __init__(self):
        """Initialize empty multi-directed graph (allows multiple edges between nodes)."""
        self.G = nx.MultiDiGraph()

        # Performance indexes for O(1) lookups
        # Maps (card_name, owner) -> instance_id for cards in play
        self._cards_in_play_index = {}

        # Counter for generating unique effect IDs
        self._effect_counter = 0

        # Counter for generating unique card_in_zone node IDs
        # This ensures no collisions when bouncing/drawing cards
        self._zone_card_counter = 0

        # Initialize submodules via composition
        self.queries = GraphQueries(self)
        self.mutations = GraphMutations(self)
        self.action_edges = ActionEdgeManager(self)
        self.effects = StaticEffectManager(self)
        self.serializer = GraphSerializer(self)

    def initialize_from_config(self, reconstructed_decks: Optional[dict] = None, seed = None):
        """
        Initialize game state with standard Lorcana rules.

        Creates initial nodes and edges for players, zones, cards, etc.
        If seed is provided, shuffles decklists deterministically.

        Args:
            reconstructed_decks: Dict of player_id -> decklist (unshuffled)
            seed: Random seed (int or str in format xxxxxxx.xxxxxxx.yy)
        """
        # Standard Lorcana rules (hardcoded constants)
        deck_size = 60
        hand_size = 7
        starting_player = "p1"
        starting_lore = 0
        players = [{"id": "p1"}, {"id": "p2"}]

        # Create seed node (first-class metadata, not connected to anything)
        if seed is not None:
            self.G.add_node("seed",
                type="seed",
                value=seed
            )

        # Shuffle decks with seed if provided
        if seed is not None and reconstructed_decks:
            from game_state.seed_utils import apply_seed_to_decks
            shuffled = apply_seed_to_decks(reconstructed_decks, seed)
            if shuffled is not None:
                reconstructed_decks = shuffled
            # If shuffled is None, seed was invalid - keep original deck order

        # Store deck orders on graph metadata for deterministic draws
        self.G.graph["deck_orders"] = reconstructed_decks or {}
        # Track deck position (how many cards drawn so far)
        self.G.graph["deck_positions"] = {pid: 0 for pid in [p["id"] for p in players]}

        # Generate unique instance IDs for each card in each deck
        # Format: "CardName.0", "CardName.1" for tracking cards through lifecycle
        deck_instance_ids = {}
        for player_id, deck in (reconstructed_decks or {}).items():
            instance_ids = []
            for idx, card_name in enumerate(deck):
                instance_id = f"{card_name}.{idx}"
                instance_ids.append(instance_id)
            deck_instance_ids[player_id] = instance_ids
        self.G.graph["deck_instance_ids"] = deck_instance_ids

        # Create turn node
        self.G.add_node("turn",
            type="turn",
            number=1,
            active_player=starting_player,
            phase="main"
        )

        # Create player nodes and zones
        for player in players:
            pid = player["id"]

            # Player node
            self.G.add_node(pid,
                type="player",
                lore=starting_lore,
                ink_available=0,
                ink_total=0,
                drops_available=0
            )

            # Edge: turn → active player (only for starting player)
            if pid == starting_player:
                self.G.add_edge("turn", pid, type="active_player")

            # Create zones for this player (including lore)
            # Zones track card_count for unknown cards instead of creating placeholder nodes
            for zone_name in [Zone.DECK, Zone.HAND, Zone.DISCARD, Zone.INKWELL, "lore"]:
                zone_id = f"{pid}-{zone_name}"
                self.G.add_node(zone_id,
                    type=NodeType.ZONE,
                    zone=zone_name,
                    owner=pid,
                    card_count=0  # Count of cards (both known and unknown)
                )
                # Edge: zone → player
                from constants import EdgeType
                self.G.add_edge(zone_id, pid, type=EdgeType.OWNED_BY)

            # Initialize hand from deck order (if we have it)
            if reconstructed_decks and pid in reconstructed_decks:
                deck_order = self.G.graph["deck_orders"][pid]
                deck_pos = self.G.graph["deck_positions"][pid]

                # Draw starting hand from deck order using position index
                cards_drawn = 0
                for i in range(hand_size):
                    if deck_pos < len(deck_order):
                        card_name = deck_order[deck_pos]
                        deck_pos += 1
                        cards_drawn += 1

                        self._zone_card_counter += 1
                        card_node_id = f"card-in-zone-{self._zone_card_counter}"
                        self.G.add_node(card_node_id,
                            type=NodeType.CARD_IN_ZONE,
                            card_name=card_name,
                            zone=Zone.HAND,
                            owner=pid
                        )
                        self.G.add_edge(card_node_id, f"{pid}-{Zone.HAND}", type="in_zone")

                # Update counts and position
                self.G.nodes[f"{pid}-{Zone.HAND}"]["card_count"] = cards_drawn
                self.G.graph["deck_positions"][pid] = deck_pos
                self.G.nodes[f"{pid}-{Zone.DECK}"]["card_count"] = len(deck_order) - deck_pos
            else:
                # No decklist - just set counts for unknown cards
                self.G.nodes[f"{pid}-{Zone.HAND}"]["card_count"] = hand_size
                self.G.nodes[f"{pid}-{Zone.DECK}"]["card_count"] = deck_size - hand_size

        # Create shared play zone
        self.G.add_node(Zone.PLAY,
            type=NodeType.ZONE,
            zone=Zone.PLAY,
            owner=None  # Shared
        )

        # Instance counter for unique IDs
        self.G.graph["card_instance_counter"] = 0

    # ========== Public API Methods ==========
    # These methods form the primary public API for GraphGameState.
    # They delegate to specialized submodules (queries, mutations, effects, etc.)
    # to maintain clean separation of concerns while providing a simple interface.

    # Query delegations
    def get_turn(self): return self.queries.get_turn()
    def get_active_player(self): return self.queries.get_active_player()
    def get_phase(self): return self.queries.get_phase()
    def get_player_lore(self, player_id): return self.queries.get_player_lore(player_id)
    def get_player_ink_available(self, player_id): return self.queries.get_player_ink_available(player_id)
    def get_player_ink_total(self, player_id): return self.queries.get_player_ink_total(player_id)
    def get_player_drops_available(self, player_id): return self.queries.get_player_drops_available(player_id)
    def get_cards_in_zone(self, player_id, zone_name): return self.queries.get_cards_in_zone(player_id, zone_name)
    def get_cards_in_play(self, player_id=None): return self.queries.get_cards_in_play(player_id)
    def get_card_state(self, instance_id): return self.queries.get_card_state(instance_id)
    def get_bag_triggers(self): return self.queries.get_bag_triggers()
    def find_card_by_name(self, card_name, owner=None): return self.queries.find_card_by_name(card_name, owner)
    def find_trigger_in_bag(self, ability_name): return self.queries.find_trigger_in_bag(ability_name)
    def get_revealed_cards(self, player_id): return self.queries.get_revealed_cards(player_id)

    # Mutation delegations
    def set_active_player(self, player_id): self.mutations.set_active_player(player_id)
    def set_turn(self, turn_number): self.mutations.set_turn(turn_number)
    def set_phase(self, phase): self.mutations.set_phase(phase)
    def add_lore(self, player_id, amount): self.mutations.add_lore(player_id, amount)
    def spend_ink(self, player_id, amount): return self.mutations.spend_ink(player_id, amount)
    def add_ink(self, player_id, amount=1, exerted=False): self.mutations.add_ink(player_id, amount, exerted)
    def refill_ink(self, player_id): self.mutations.refill_ink(player_id)
    def use_drop(self, player_id): return self.mutations.use_drop(player_id)
    def refill_drops(self, player_id, amount=1): self.mutations.refill_drops(player_id, amount)
    def move_card_between_zones(self, card_name, from_player, from_zone, to_player, to_zone):
        return self.mutations.move_card_between_zones(card_name, from_player, from_zone, to_player, to_zone)
    def remove_card_from_zone(self, player_id, zone_name, card_name):
        return self.mutations.remove_card_from_zone(player_id, zone_name, card_name)
    def add_card_to_zone(self, player_id, zone_name, card_name, instance_id=None):
        self.mutations.add_card_to_zone(player_id, zone_name, card_name, instance_id=instance_id)
    def play_card_to_board(self, instance_id, card_name, player_id, card_type, entered_turn, cost):
        return self.mutations.play_card_to_board(instance_id, card_name, player_id, card_type, entered_turn, cost)
    def remove_card_from_play(self, instance_id): self.mutations.remove_card_from_play(instance_id)
    def exert_card(self, instance_id): self.mutations.exert_card(instance_id)
    def ready_card(self, instance_id): self.mutations.ready_card(instance_id)
    def ready_all_cards(self, player_id): self.mutations.ready_all_cards(player_id)
    def damage_card(self, instance_id, amount): self.mutations.damage_card(instance_id, amount)
    def add_trigger_to_bag(self, ability, player_id, source_id):
        self.mutations.add_trigger_to_bag(ability, player_id, source_id)
    def remove_trigger_from_bag(self, ability_name): return self.mutations.remove_trigger_from_bag(ability_name)
    def get_next_instance_id(self, card_name, line_number=None):
        return self.mutations.get_next_instance_id(card_name, line_number)

    # Action edge delegations (primitives only - orchestration is in rules_engine/action_space.py)
    def has_action_edge(self, from_node, to_node, action_type):
        return self.action_edges.has_action_edge(from_node, to_node, action_type)
    def clear_action_edges(self): self.action_edges.clear_action_edges()

    # Action edge primitives (called by rules_engine/action_space.py)
    def add_action_edge(self, from_node: str, to_node: str, edge_type: str, action_line: str = None):
        """
        Add an action edge to the graph.

        This primitive is used by rules_engine/action_space.py to add legal actions
        after determining what's valid based on game rules.

        Args:
            from_node: Source node ID
            to_node: Target node ID
            edge_type: Type of action edge (can_quest, can_challenge, etc.)
            action_line: Optional action line DSL string for the log
        """
        edge_data = {"type": edge_type}
        if action_line:
            edge_data["action_line"] = action_line
        self.G.add_edge(from_node, to_node, **edge_data)

    # Static effect delegations
    def create_static_effect(self, effect_name, source_id, modifications, targets=None,
                           expires="end_of_turn", target_selector=None, condition=None):
        return self.effects.create_static_effect(effect_name, source_id, modifications,
                                                targets, expires, target_selector, condition)
    def update_dynamic_effects_for_card(self, instance_id):
        self.effects.update_dynamic_effects_for_card(instance_id)
    def get_modifications_for_card(self, instance_id):
        return self.effects.get_modifications_for_card(instance_id)
    def cleanup_expired_effects(self, expire_type="end_of_turn"):
        self.effects.cleanup_expired_effects(expire_type)
    def sync_conditional_static_effects(self, instance_id):
        self.effects.sync_conditional_static_effects(instance_id)
    def activate_conditional_static_abilities(self, active_player):
        self.effects.activate_conditional_static_abilities(active_player)

    # Serialization delegations
    def add_possible_play_nodes(self, player_id, decklist):
        self.serializer.add_possible_play_nodes(player_id, decklist)
    def to_dict(self): return self.serializer.to_dict()
