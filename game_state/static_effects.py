#!/usr/bin/env python3
"""
Static effects management for GraphGameState.

Handles creation, modification, and cleanup of continuous effects
that modify cards in play.
"""

from typing import List, Optional

from constants import NodeType, EdgeType, Expiration, Condition
from rules_engine.abilities import CARD_ABILITIES
from rules_engine.queries import get_opponent


class StaticEffectManager:
    """
    Manages static effects (continuous buffs/debuffs) on the game state graph.

    Static effects are represented as nodes with modification edges to targets.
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

    # ========== Effect Creation ==========

    def create_static_effect(self, effect_name: str, source_id: str, modifications: dict, targets: List[str] = None, expires: str = Expiration.END_OF_TURN, target_selector: str = None, condition: str = None):
        """
        Create a static effect that modifies card(s).

        Args:
            effect_name: Name of the effect (e.g., "burst-of-speed")
            source_id: Instance ID of card that created the effect
            modifications: Dict of modifications (e.g., {"keywords": ["Evasive"]})
            targets: List of instance IDs to modify (if None, targets self)
            expires: When to clean up ("end_of_turn", "end_of_opponents_turn", "permanent")
            target_selector: Dynamic target selector (e.g., "other_characters_you_control")
            condition: Condition for effect to be active (e.g., "while_undamaged")

        Returns:
            str: Effect node ID
        """
        # Generate unique effect ID
        self.state._effect_counter += 1
        effect_id = f"effect-{effect_name}-{self.state._effect_counter}"

        # Create effect node
        node_attrs = {
            "type": NodeType.STATIC_EFFECT,
            "effect_name": effect_name,
        }

        # Store condition on node if provided
        if condition:
            node_attrs["condition"] = condition

        # Store target selector and modifications on node for re-evaluation
        if target_selector:
            node_attrs["target_selector"] = target_selector
            node_attrs["modifications"] = modifications

        # Store modifications on node for WHILE_UNDAMAGED condition
        if condition == Condition.WHILE_UNDAMAGED:
            node_attrs["modifications"] = modifications

        self.G.add_node(effect_id, **node_attrs)

        # Required edges
        edge_attrs = {"type": EdgeType.EXPIRES_WITH, "expires": expires}
        # For "end_of_next_turn", store the turn it was created
        if expires == Expiration.END_OF_NEXT_TURN:
            edge_attrs["created_turn"] = self.state.queries.get_turn()
        self.G.add_edge(effect_id, "turn", **edge_attrs)
        self.G.add_edge(source_id, effect_id, type=EdgeType.FROM_SOURCE)  # source → effect

        # Modification edges (carry the actual modification data)
        if targets is None and not target_selector:
            targets = [source_id]

        if targets:
            for target_id in targets:
                self.G.add_edge(
                    effect_id,
                    target_id,
                    type=EdgeType.MODIFIES,
                    **modifications  # Store modifications on the edge
                )
        elif target_selector:
            # Dynamic targets - compute initial targets now
            targets = self._compute_effect_targets(source_id, target_selector)
            for target_id in targets:
                self.G.add_edge(
                    effect_id,
                    target_id,
                    type=EdgeType.MODIFIES,
                    **modifications
                )

        return effect_id

    # ========== Target Computation ==========

    def _compute_effect_targets(self, source_id: str, target_selector) -> List[str]:
        """
        Compute target list based on selector.

        Args:
            source_id: Instance ID of the source card
            target_selector: Either a callable (state, player, source, card_id) -> bool
                           or a string (legacy support)

        Returns:
            List of instance IDs that match the selector
        """
        source_state = self.state.queries.get_card_state(source_id)
        if not source_state:
            return []

        owner = source_state.get("owner")

        # NEW: Handle callable selectors
        if callable(target_selector):
            all_cards_in_play = self.state.queries.get_cards_in_play(owner)
            opponent_cards = self.state.queries.get_cards_in_play(get_opponent(owner))
            all_cards = all_cards_in_play + opponent_cards

            return [
                card_id for card_id in all_cards
                if target_selector(self.state, owner, source_id, card_id)
            ]

        # LEGACY: Handle string selectors (for backwards compatibility)
        if target_selector == "other_characters_you_control":
            return [
                card_id for card_id in self.state.queries.get_cards_in_play(owner)
                if card_id != source_id
            ]

        return []

    def update_dynamic_effects_for_card(self, instance_id: str):
        """
        When a card enters/leaves play, update modifies edges from dynamic effects.

        This is called after play_card_to_board() or remove_card_from_play().
        """
        # Find all effects with target_selector
        for effect_id, effect_data in self.G.nodes(data=True):
            if effect_data.get("type") != NodeType.STATIC_EFFECT:
                continue

            target_selector = effect_data.get("target_selector")
            if not target_selector:
                continue  # Static targets, no update needed

            # Get source of this effect
            source_edges = [(u, v) for u, v, d in self.G.in_edges(effect_id, data=True) if d.get("type") == EdgeType.FROM_SOURCE]
            if not source_edges:
                continue

            source_id = source_edges[0][0]

            # Re-compute targets
            new_targets = self._compute_effect_targets(source_id, target_selector)
            modifications = effect_data.get("modifications", {})

            # Remove old modifies edges
            old_modifies = [(u, v) for u, v, d in self.G.out_edges(effect_id, data=True) if d.get("type") == EdgeType.MODIFIES]
            for u, v in old_modifies:
                self.G.remove_edge(u, v)

            # Add new modifies edges
            for target_id in new_targets:
                self.G.add_edge(
                    effect_id,
                    target_id,
                    type=EdgeType.MODIFIES,
                    **modifications
                )

    # ========== Effect Queries ==========

    def get_modifications_for_card(self, instance_id: str) -> dict:
        """
        Get all active modifications affecting a card by reading incoming modifies edges.

        Returns dict with keys: keywords, strength, willpower, lore, challenger, resist, cant_ready, etc.
        """
        result = {
            "keywords": [],
            "strength": 0,
            "willpower": 0,
            "lore": 0,
            "challenger": 0,
            "resist": 0,
            "cant_ready": False,
        }

        # Find all incoming edges of type MODIFIES
        for pred in self.G.predecessors(instance_id):
            if self.G.nodes[pred].get("type") == NodeType.STATIC_EFFECT:
                # MultiDiGraph: iterate through all edges
                edge_dict = self.G[pred][instance_id]
                for edge_key, edge_data in edge_dict.items():
                    if edge_data.get("type") == EdgeType.MODIFIES:
                        # Modifications are stored on the edge itself

                        # Merge keywords
                        if "keywords" in edge_data:
                            result["keywords"].extend(edge_data["keywords"])

                        # Add stat modifiers
                        for stat in ["strength", "willpower", "lore", "challenger", "resist"]:
                            if stat in edge_data:
                                result[stat] += edge_data[stat]

                        # Boolean modifiers (if any is True, result is True)
                        if "cant_ready" in edge_data:
                            result["cant_ready"] = result["cant_ready"] or edge_data["cant_ready"]

        return result

    # ========== Effect Cleanup ==========

    def cleanup_expired_effects(self, expire_type: str = Expiration.END_OF_TURN):
        """
        Remove effects that have expired.

        Args:
            expire_type: Type of expiration ("end_of_turn", "end_of_opponents_turn")
        """
        effects_to_remove = []
        current_turn = self.state.queries.get_turn()

        # Find all effects that expire with current turn
        for pred in self.G.predecessors("turn"):
            if self.G.nodes[pred].get("type") == NodeType.STATIC_EFFECT:
                # MultiDiGraph: iterate through all edges
                edge_dict = self.G[pred]["turn"]
                for edge_key, edge_data in edge_dict.items():
                    if edge_data.get("type") == EdgeType.EXPIRES_WITH:
                        expires = edge_data.get("expires")

                        # Handle "end_of_next_turn" - expires after 2 turns
                        if expires == Expiration.END_OF_NEXT_TURN:
                            created_turn = edge_data.get("created_turn", 0)
                            # Effect expires at start of turn (created_turn + 2)
                            # E.g., created turn 17, expires at start of turn 19
                            if current_turn >= created_turn + 2:
                                effects_to_remove.append(pred)
                                break
                        # Handle standard expire types
                        elif expires == expire_type:
                            effects_to_remove.append(pred)
                            break

        # Remove expired effects
        for effect_id in effects_to_remove:
            self.G.remove_node(effect_id)

    def _remove_effects_from_source(self, source_id: str):
        """Remove all effect nodes that were created by a specific card."""
        effects_to_remove = []

        # Find effects with from_source edge FROM this card (source → effect)
        for successor in self.G.successors(source_id):
            if self.G.nodes[successor].get("type") == NodeType.STATIC_EFFECT:
                # MultiDiGraph: check all edges between these nodes
                edge_dict = self.G[source_id][successor]
                for edge_key, edge_data in edge_dict.items():
                    if edge_data.get("type") == EdgeType.FROM_SOURCE:
                        effects_to_remove.append(successor)
                        break

        # Remove the effects
        for effect_id in effects_to_remove:
            self.G.remove_node(effect_id)

    # ========== Conditional Effects ==========

    def sync_conditional_static_effects(self, instance_id: str):
        """
        Sync WHILE_UNDAMAGED effects based on current damage state.

        Creates/removes modifies edges based on whether card is damaged.
        Called after damage changes.

        Args:
            instance_id: Instance ID of card whose damage state changed
        """
        card_state = self.state.queries.get_card_state(instance_id)
        if not card_state:
            return

        damage = card_state.get("damage", 0)

        # Find all static effects that source from this card
        for succ in list(self.G.successors(instance_id)):
            if self.G.nodes.get(succ, {}).get("type") != NodeType.STATIC_EFFECT:
                continue

            effect_node = self.G.nodes[succ]
            condition = effect_node.get("condition")

            if condition != Condition.WHILE_UNDAMAGED:
                continue

            # Check if modifies edge exists
            has_edge = self.G.has_edge(succ, instance_id)
            should_have_edge = (damage == 0)

            if should_have_edge and not has_edge:
                # Add edge
                mods = effect_node.get("modifications", {})
                self.G.add_edge(succ, instance_id, type=EdgeType.MODIFIES, **mods)
            elif not should_have_edge and has_edge:
                # Remove edge
                self.G.remove_edge(succ, instance_id)

    def activate_conditional_static_abilities(self, active_player: str):
        """
        Create effects for static abilities with turn-based conditions.

        Called at start of turn to activate abilities like "During your turn, gains X".

        Args:
            active_player: Player whose turn just started
        """
        # Check all cards in play owned by active player
        for instance_id in self.state.queries.get_cards_in_play():
            card_state = self.state.queries.get_card_state(instance_id)
            if card_state.get("owner") != active_player:
                continue

            card_name = card_state.get("card_name")
            if not card_name:
                continue

            # Check for static abilities
            card_abilities = CARD_ABILITIES.get(card_name, {})
            static_abilities = card_abilities.get("static_ability", {})

            for ability_name, ability_config in static_abilities.items():
                condition = ability_config.get("condition", Condition.ALWAYS)
                mods = ability_config.get("modifications", {})
                target_selector = ability_config.get("target_selector")

                if condition == Condition.DURING_YOUR_TURN:
                    # Temporary effect that expires at end of turn
                    self.create_static_effect(
                        effect_name=ability_name,
                        source_id=instance_id,
                        modifications=mods,
                        targets=None if not target_selector else None,
                        target_selector=target_selector,
                        expires=Expiration.END_OF_TURN
                    )
                elif condition == Condition.ALWAYS:
                    # Permanent effect
                    self.create_static_effect(
                        effect_name=ability_name,
                        source_id=instance_id,
                        modifications=mods,
                        targets=None if not target_selector else None,
                        target_selector=target_selector,
                        expires=Expiration.PERMANENT
                    )
                elif condition == Condition.WHILE_UNDAMAGED:
                    # Permanent effect, but edge presence depends on damage state
                    # Only create modifies edge if undamaged
                    damage = card_state.get("damage", 0)
                    self.create_static_effect(
                        effect_name=ability_name,
                        source_id=instance_id,
                        modifications=mods,
                        targets=[instance_id] if damage == 0 else [],
                        expires=Expiration.PERMANENT,
                        condition=condition
                    )

    # ========== Keyword Effects ==========
    # MOVED TO: rules_engine/effects/keywords.py
    # Keyword effect application is now handled by rules engine
