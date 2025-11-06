"""
Generate game tree route - explores all possible game states from a given log.

Creates a graph-of-graphs where:
- Each node is a complete game state
- Edges represent possible actions from that state
- Explored edges link to actual resulting states
- Unexplored edges link to placeholder nodes

POST /generate-game-tree
Body: {
    "lines": ["s:t1", "i:card-name", "pass"],
    "seed": 42,
    "decks": {
        "p1": "blurple",
        "p2": "yellow-steel"
    }
}
Returns: {
    nodes: {
        "state_0": {explored: true, line_index: 0, game_state: {...}},
        "unexplored_state_0_action_5": {explored: false, parent_state: "state_0"}
    },
    edges: [
        {from: "state_0", to: "state_1", action: "s:t1", explored: true},
        {from: "state_0", to: "unexplored_...", action: "i:...", explored: false}
    ]
}
"""

from flask import request, jsonify
from log_parser import (
    initialize_game_state,
    replay_log_lines,
    format_state_for_output
)
from data.decks import get_deck


def extract_action_edges(game_state):
    """Extract all possible action edges from a game state.

    Returns list of dicts with action information:
    [
        {
            "from_node": "character:Simba.42",
            "to_node": "player:p1",
            "edge_type": "can_quest",
            "action_description": "q:Simba.42"
        },
        ...
    ]
    """
    actions = []
    state_dict = game_state.to_dict()

    # Find all action edges (edges with type starting with "can_")
    for edge in state_dict.get("edges", []):
        edge_type = edge.get("type", "")
        if edge_type.startswith("can_"):
            # Prefer action_line from edge if available (set by graph_state)
            action_line = edge.get("action_line")
            if not action_line:
                # Fall back to formatting from edge structure
                action_line = _format_action_from_edge(edge, edge_type)

            action_info = {
                "from_node": edge.get("from"),
                "to_node": edge.get("to"),
                "edge_type": edge_type,
                "action_description": action_line,
                "edge_properties": edge.get("properties", {})
            }
            actions.append(action_info)

    return actions


def _format_action_from_edge(edge, edge_type):
    """Convert an action edge into a log line format action string.

    This is a best-effort conversion - some actions may not be perfectly representable.
    """
    from_node = edge.get("from", "")
    to_node = edge.get("to", "")
    props = edge.get("properties", {})

    # Extract instance ID from node ID (e.g., "character:Simba.42" -> "Simba.42")
    def extract_instance(node_id):
        if ":" in node_id:
            return node_id.split(":", 1)[1]
        return node_id

    if edge_type == "can_quest":
        return f"q:{extract_instance(from_node)}"

    elif edge_type == "can_challenge":
        return f"c:{extract_instance(from_node)} {extract_instance(to_node)}"

    elif edge_type == "can_ink":
        # Card in hand - we need the card name from node properties
        # This is tricky since we don't have the full node data here
        return f"i:<card-from-{extract_instance(from_node)}>"

    elif edge_type == "can_play":
        return f"p:<card-from-{extract_instance(from_node)}>"

    elif edge_type == "can_sing":
        # Sing format: s:song-name:singer-instance
        return f"s:<song>:{extract_instance(from_node)}"

    elif edge_type == "can_target":
        # Bag ability targeting
        ability = extract_instance(from_node)
        target = extract_instance(to_node)
        return f"b:{ability} target:{target}"

    elif edge_type == "can_accept":
        return f"b:{extract_instance(from_node)} accept"

    elif edge_type == "can_decline":
        return f"b:{extract_instance(from_node)} decline"

    else:
        return f"<{edge_type}:{from_node}->{to_node}>"


def build_game_tree(decklists, seed, log_lines):
    """Build a game tree from the given log lines.

    For each line in the log, we:
    1. Generate the state at that point
    2. Extract summary information (turn, lore, active player, etc.)
    3. Record all possible actions from that state
    4. Link explored actions to their resulting states

    Args:
        decklists: Player decks
        seed: Random seed
        log_lines: Log lines to replay

    Returns:
        dict with "nodes" and "edges" for the game tree (all states)
    """
    meta_nodes = {}
    meta_edges = []

    # Generate state for each line in the log (cumulative)
    for line_idx in range(len(log_lines) + 1):
        # Get lines up to this point
        lines_so_far = log_lines[:line_idx]

        # Initialize and replay
        state = initialize_game_state(decklists=decklists, seed=seed)
        state = replay_log_lines(state, lines_so_far)

        # Extract summary info instead of full game state
        state_dict = format_state_for_output(state)
        metadata = state_dict.get("metadata", {})

        # Get lore for each player
        p1_lore = 0
        p2_lore = 0
        for node_id, node in state_dict.get("nodes", {}).items():
            if node.get("type") == "player":
                player_id = node.get("properties", {}).get("player_id")
                lore = node.get("properties", {}).get("lore", 0)
                if player_id == "p1":
                    p1_lore = lore
                elif player_id == "p2":
                    p2_lore = lore

        # Store this state node with summary only
        state_id = f"state_{line_idx}"
        meta_nodes[state_id] = {
            "explored": True,
            "line_index": line_idx,
            "summary": {
                "line": line_idx,
                "turn": metadata.get("turn_number", 0),
                "active_player": metadata.get("active_player", "p1"),
                "phase": metadata.get("phase", "main"),
                "p1_lore": p1_lore,
                "p2_lore": p2_lore
            }
        }

        # If this isn't the first state, create edge for the action taken
        if line_idx > 0:
            prev_state_id = f"state_{line_idx - 1}"
            action_taken = log_lines[line_idx - 1]

            meta_edges.append({
                "from": prev_state_id,
                "to": state_id,
                "log_line": action_taken,
                "explored": True
            })

        # Extract all possible actions from this state
        possible_actions = extract_action_edges(state)

        # For each possible action, create an edge
        # These are the log lines that COULD have been executed but weren't
        for action_idx, action_info in enumerate(possible_actions):
            # Check if this action was actually taken (i.e., it leads to next explored state)
            action_desc = action_info["action_description"]
            is_explored = (line_idx < len(log_lines) and
                          log_lines[line_idx].strip().startswith(action_desc.split("<")[0]))

            if is_explored:
                # This action leads to the next explored state
                # Edge already created above when we processed that state, skip duplicate
                continue
            else:
                # This action is unexplored - create edge with no target node
                # The edge represents a possible action that wasn't taken
                meta_edges.append({
                    "from": state_id,
                    "to": None,  # No target - this path wasn't explored
                    "log_line": action_desc,
                    "explored": False
                })

    return {
        "nodes": meta_nodes,
        "edges": meta_edges,
        "metadata": {
            "total_states": len(log_lines) + 1,
            "explored_states": len(log_lines) + 1,
            "unexplored_branches": sum(1 for e in meta_edges if not e["explored"])
        }
    }


def register_game_tree_routes(app):
    """Register game tree routes with the Flask app."""

    @app.route("/generate-game-tree", methods=["POST"])
    def generate_game_tree():
        """
        Generate a game tree from log lines - graph of all possible game states.

        Request JSON:
        {
            "lines": ["s:t1", "i:card-name", "pass", ...],
            "seed": 42,
            "decks": {
                "p1": "blurple",
                "p2": "yellow-steel"
            }
        }

        Returns game tree format with meta-nodes (states) and meta-edges (transitions).
        """
        data = request.get_json()

        # Validate required fields (same as generate-graph)
        if not data:
            return jsonify({"error": "Missing request body"}), 400

        if "lines" not in data:
            return jsonify({"error": "Missing 'lines' in request body"}), 400

        if "seed" not in data:
            return jsonify({"error": "Missing 'seed' in request body"}), 400

        if "decks" not in data:
            return jsonify({"error": "Missing 'decks' in request body"}), 400

        log_lines = data["lines"]
        seed = data["seed"]
        deck_names = data["decks"]

        if not isinstance(log_lines, list):
            return jsonify({"error": "'lines' must be a list"}), 400

        if not isinstance(deck_names, dict):
            return jsonify({"error": "'decks' must be a dict"}), 400

        if not isinstance(seed, (int, str)):
            return jsonify({"error": "'seed' must be an integer or string"}), 400

        # Load the decks
        try:
            decklists = {}
            for player_id, deck_name in deck_names.items():
                decklists[player_id] = get_deck(deck_name)
        except FileNotFoundError as e:
            return jsonify({"error": str(e)}), 404
        except Exception as e:
            return jsonify({"error": f"Failed to load decks: {str(e)}"}), 500

        # Build the game tree
        try:
            game_tree = build_game_tree(decklists, seed, log_lines)
            return jsonify(game_tree)
        except Exception as e:
            return jsonify({"error": f"Failed to generate game tree: {str(e)}"}), 500
