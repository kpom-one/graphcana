"""
Generate metagraph route - cross-game decision graph for all games with same seed.

Creates a graph where:
- Each node is a unique game state (identified by deep_hash)
- Edges represent actions that transition between states
- Multiple games can reach the same state (node merging via hash)
- Unexplored edges point to null

POST /generate-metagraph
Body: {
    "seed": "012345d.42319ae.82",
    "max_turn": 5,  // optional
    "max_line": 20,  // optional
    "include_unexplored": true,  // optional (default true)
    "include_full_state": false,  // optional (default false)
    "game_names": ["game1"]  // optional
}

Returns: {
    "nodes": {
        "d4a7f9e2c1b3": {
            "deep_hash": "...",
            "light_hash": "...",
            "summary": {...},
            "reached_by": [...],
            "visit_count": 2
        }
    },
    "edges": [...],
    "metadata": {...}
}
"""

import hashlib
import json
from typing import Dict, List, Any, Optional
from flask import request, jsonify

from log_parser import initialize_game_state, replay_log_lines, format_state_for_output
from data.decks import get_deck
from server.database import load_games_by_seed
from server.routes.game_tree import extract_action_edges


def extract_canonical_state(game_state) -> Dict[str, Any]:
    """
    Extract canonical representation of game state for deep hashing.

    Must be deterministic - same state always produces same hash.
    Includes full game graph structure (zones, cards, board state, etc.)

    Args:
        game_state: GraphGameState instance

    Returns:
        Canonical dict representation
    """
    state_dict = format_state_for_output(game_state)

    canonical = {
        "turn": state_dict["metadata"].get("turn", 0),
        "active_player": state_dict["metadata"].get("active_player", "p1"),
        "phase": state_dict["metadata"].get("phase", "main"),
        "players": {},
        "zones": {},
        "board": [],
        "bag": [],
        "static_effects": []
    }

    # Extract player resources
    for node_id, node in state_dict["nodes"].items():
        if node["type"] == "player":
            # node_id is "p1" or "p2"
            canonical["players"][node_id] = {
                "lore": node.get("lore", 0),
                "ink_available": node.get("ink_available", 0),
                "ink_total": node.get("ink_total", 0)
            }

    # Extract zone contents (sorted for determinism)
    # Group cards by zone
    zone_cards = {}
    for node_id, node in state_dict["nodes"].items():
        if node["type"] == "card_in_zone":
            zone_id = node.get("zone", "")
            if zone_id not in zone_cards:
                zone_cards[zone_id] = []

            zone_cards[zone_id].append({
                "position": node.get("position", 0),
                "card_name": node.get("card_name", "")
            })

    # Sort each zone by position
    for zone_id in sorted(zone_cards.keys()):
        canonical["zones"][zone_id] = sorted(zone_cards[zone_id], key=lambda x: x["position"])

    # Extract board state (characters/items in play)
    for node_id, node in state_dict["nodes"].items():
        if node["type"] in ["character", "item"]:
            canonical["board"].append({
                "id": node_id,
                "type": node["type"],
                "card_name": node.get("card_name", ""),
                "owner": node.get("owner", ""),
                "damage": node.get("damage", 0),
                "exerted": node.get("exerted", False),
                "can_act": node.get("can_act", True)
            })

    # Sort board by ID for determinism
    canonical["board"].sort(key=lambda x: x["id"])

    # Extract abilities in bag
    for node_id, node in state_dict["nodes"].items():
        if node["type"] == "ability":
            canonical["bag"].append({
                "id": node_id,
                "ability_name": node.get("ability_name", "")
            })
    canonical["bag"].sort(key=lambda x: x["id"])

    # Extract static effects
    for node_id, node in state_dict["nodes"].items():
        if node["type"] == "static-effect":
            canonical["static_effects"].append({
                "id": node_id,
                "effect_type": node.get("effect_type", "")
            })
    canonical["static_effects"].sort(key=lambda x: x["id"])

    return canonical


def extract_summary(game_state) -> Dict[str, Any]:
    """
    Extract summary statistics from game state for light hashing.

    Args:
        game_state: GraphGameState instance

    Returns:
        Summary dict with aggregated stats
    """
    state_dict = format_state_for_output(game_state)
    metadata = state_dict["metadata"]

    # Initialize summary
    summary = {
        "turn": metadata.get("turn", 0),
        "active_player": metadata.get("active_player", "p1"),
        "phase": metadata.get("phase", "main"),
        "p1_lore": 0,
        "p2_lore": 0,
        "p1_ink_available": 0,
        "p2_ink_available": 0,
        "p1_ink_total": 0,
        "p2_ink_total": 0,
        "p1_hand_size": 0,
        "p2_hand_size": 0,
        "p1_deck_size": 0,
        "p2_deck_size": 0,
        "p1_discard_size": 0,
        "p2_discard_size": 0,
        "p1_board_size": 0,
        "p2_board_size": 0,
        "abilities_in_bag": 0,
        "static_effects_active": 0
    }

    # Extract player resources
    for node_id, node in state_dict["nodes"].items():
        if node["type"] == "player":
            # node_id is "p1" or "p2"
            prefix = node_id
            summary[f"{prefix}_lore"] = node.get("lore", 0)
            summary[f"{prefix}_ink_available"] = node.get("ink_available", 0)
            summary[f"{prefix}_ink_total"] = node.get("ink_total", 0)

    # Count zone sizes
    for node_id, node in state_dict["nodes"].items():
        if node["type"] == "card_in_zone":
            zone = node.get("zone", "")
            # zone format: "hand", "deck", etc. (not prefixed with player)
            # owner is separate field
            owner = node.get("owner", "")
            if owner and zone:
                key = f"{owner}_{zone}_size"
                if key in summary:
                    summary[key] += 1

    # Count board sizes
    for node_id, node in state_dict["nodes"].items():
        if node["type"] in ["character", "item"]:
            owner = node.get("owner", "")
            if owner:
                summary[f"{owner}_board_size"] += 1

    # Count abilities and effects
    for node_id, node in state_dict["nodes"].items():
        if node["type"] == "ability":
            summary["abilities_in_bag"] += 1
        elif node["type"] == "static-effect":
            summary["static_effects_active"] += 1

    return summary


def compute_deep_hash(game_state) -> str:
    """
    Compute deep hash from canonical state.

    Uses full game state structure for maximum accuracy.

    Args:
        game_state: GraphGameState instance

    Returns:
        12-character hex hash
    """
    canonical = extract_canonical_state(game_state)
    serialized = json.dumps(canonical, sort_keys=True)
    full_hash = hashlib.sha256(serialized.encode()).hexdigest()
    return full_hash[:12]


def compute_light_hash(game_state) -> str:
    """
    Compute light hash from summary only.

    Uses aggregated statistics for potential meta-analysis.

    Args:
        game_state: GraphGameState instance

    Returns:
        6-character hex hash
    """
    summary = extract_summary(game_state)
    serialized = json.dumps(summary, sort_keys=True)
    full_hash = hashlib.sha256(serialized.encode()).hexdigest()
    return full_hash[:6]


def build_metagraph(
    seed: str,
    max_turn: Optional[int] = None,
    max_line: Optional[int] = None,
    include_unexplored: bool = True,
    include_full_state: bool = False,
    game_names: Optional[List[str]] = None
) -> Dict[str, Any]:
    """
    Build metagraph from all games with the given seed.

    Args:
        seed: Game seed to query
        max_turn: Optional filter - only include states up to this turn
        max_line: Optional filter - only include states up to this line
        include_unexplored: Whether to include unexplored edges (default True)
        include_full_state: Whether to include full game state in nodes (default False)
        game_names: Optional list of specific games to include

    Returns:
        Metagraph dict with nodes, edges, and metadata
    """
    # Load all games with this seed
    games = load_games_by_seed(seed)

    if not games:
        return {
            "nodes": {},
            "edges": [],
            "metadata": {
                "seed": seed,
                "total_games_analyzed": 0,
                "unique_states_deep": 0,
                "unique_states_light": 0,
                "total_transitions": 0,
                "unexplored_actions": 0,
                "max_turn_reached": 0,
                "decks": {}
            }
        }

    # Filter by game names if specified
    if game_names:
        games = [g for g in games if g["name"] in game_names]

    # Load decks (same for all games with same seed)
    deck_names = games[0]["decks"]
    decklists = {}
    for player_id, deck_name in deck_names.items():
        decklists[player_id] = get_deck(deck_name)

    # Build metagraph
    nodes = {}
    edges_dict = {}  # Use dict to deduplicate: (from, to, action) -> edge
    light_hash_set = set()  # Track unique light hashes
    max_turn_seen = 0

    # Process each game
    for game in games:
        game_name = game["name"]
        log_lines = game["lines"]

        # Track previous state for edge creation
        prev_deep_hash = None

        # Generate state for each line in the log (cumulative)
        for line_idx in range(len(log_lines) + 1):
            # Apply max_line filter
            if max_line is not None and line_idx > max_line:
                break

            # Get lines up to this point
            lines_so_far = log_lines[:line_idx]

            # Initialize and replay
            state = initialize_game_state(decklists=decklists, seed=seed)
            state = replay_log_lines(state, lines_so_far)

            # Compute hashes
            deep_hash = compute_deep_hash(state)
            light_hash = compute_light_hash(state)
            light_hash_set.add(light_hash)

            # Extract summary
            summary = extract_summary(state)

            # Apply max_turn filter
            if max_turn is not None and summary["turn"] > max_turn:
                break

            max_turn_seen = max(max_turn_seen, summary["turn"])

            # Create or update node
            if deep_hash not in nodes:
                node_data = {
                    "deep_hash": deep_hash,
                    "light_hash": light_hash,
                    "summary": summary,
                    "reached_by": [],
                    "visit_count": 0
                }

                # Optionally include full state
                if include_full_state:
                    node_data["game_state"] = format_state_for_output(state)

                nodes[deep_hash] = node_data

            # Record how this state was reached
            nodes[deep_hash]["reached_by"].append({
                "game_name": game_name,
                "line_index": line_idx,
                "action_sequence": lines_so_far.copy()
            })
            nodes[deep_hash]["visit_count"] += 1

            # Create edge from previous state (if exists)
            if prev_deep_hash is not None and line_idx > 0:
                action = log_lines[line_idx - 1]
                edge_key = (prev_deep_hash, deep_hash, action)

                if edge_key not in edges_dict:
                    edges_dict[edge_key] = {
                        "from": prev_deep_hash,
                        "to": deep_hash,
                        "action": action,
                        "explored": True,
                        "games": [],
                        "frequency": 0
                    }

                # Track which games took this edge
                if game_name not in edges_dict[edge_key]["games"]:
                    edges_dict[edge_key]["games"].append(game_name)
                edges_dict[edge_key]["frequency"] += 1

            # Extract unexplored edges (if requested)
            if include_unexplored:
                possible_actions = extract_action_edges(state)

                for action_info in possible_actions:
                    action_desc = action_info["action_description"]

                    # Check if this action was actually taken
                    is_explored = (line_idx < len(log_lines) and
                                   log_lines[line_idx].strip().startswith(action_desc.split("<")[0]))

                    if not is_explored:
                        # Create unexplored edge
                        edge_key = (deep_hash, None, action_desc)

                        if edge_key not in edges_dict:
                            edges_dict[edge_key] = {
                                "from": deep_hash,
                                "to": None,
                                "action": action_desc,
                                "explored": False,
                                "games": [],
                                "frequency": 0
                            }

            # Update previous hash for next iteration
            prev_deep_hash = deep_hash

    # Convert edges dict to list
    edges = list(edges_dict.values())

    # Compute metadata
    explored_edges = [e for e in edges if e["explored"]]
    unexplored_edges = [e for e in edges if not e["explored"]]

    metadata = {
        "seed": seed,
        "total_games_analyzed": len(games),
        "unique_states_deep": len(nodes),
        "unique_states_light": len(light_hash_set),
        "total_transitions": len(explored_edges),
        "unexplored_actions": len(unexplored_edges),
        "max_turn_reached": max_turn_seen,
        "decks": deck_names
    }

    return {
        "nodes": nodes,
        "edges": edges,
        "metadata": metadata
    }


def register_metagraph_routes(app):
    """Register metagraph routes with the Flask app."""

    @app.route("/generate-metagraph", methods=["POST"])
    def generate_metagraph():
        """
        Generate a metagraph from all games with the given seed.

        Request JSON:
        {
            "seed": "012345d.42319ae.82",
            "max_turn": 5,  // optional
            "max_line": 20,  // optional
            "include_unexplored": true,  // optional (default true)
            "include_full_state": true,  // optional (default true)
            "game_names": ["game1"]  // optional
        }

        Returns metagraph with nodes (unique states) and edges (transitions).
        """
        data = request.get_json()

        # Validate required fields
        if not data:
            return jsonify({"error": "Missing request body"}), 400

        if "seed" not in data:
            return jsonify({"error": "Missing 'seed' in request body"}), 400

        seed = data["seed"]
        max_turn = data.get("max_turn")
        max_line = data.get("max_line")
        include_unexplored = data.get("include_unexplored", True)
        include_full_state = data.get("include_full_state", True)
        game_names = data.get("game_names")

        # Build the metagraph
        try:
            metagraph = build_metagraph(
                seed=seed,
                max_turn=max_turn,
                max_line=max_line,
                include_unexplored=include_unexplored,
                include_full_state=include_full_state,
                game_names=game_names
            )
            return jsonify(metagraph)
        except FileNotFoundError as e:
            return jsonify({"error": str(e)}), 404
        except Exception as e:
            return jsonify({"error": f"Failed to generate metagraph: {str(e)}"}), 500
