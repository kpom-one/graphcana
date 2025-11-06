"""
Generate graph route - given a list of log lines, generate the graph representation of the game.

Simple, dumb, lightweight. No bells, no whistles.

POST /generate-graph
Body: {
    "lines": ["s:t1", "i:card-name", "pass"],
    "seed": 42,
    "decks": {
        "p1": "blurple",
        "p2": "yellow-steel"
    }
}
Returns: {nodes: {...}, edges: [...], metadata: {...}}
"""

from flask import request, jsonify
from log_parser import (
    initialize_game_state,
    replay_log_lines,
    format_state_for_output
)
from data.decks import get_deck


def register_generate_graph_routes(app):
    """Register generate graph routes with the Flask app."""

    @app.route("/generate-graph", methods=["POST"])
    def generate_graph():
        """
        Generate graph from a list of log lines and return the resulting graph state.

        Request JSON:
        {
            "lines": ["s:t1", "i:card-name", "pass", ...],
            "seed": 42,
            "decks": {
                "p1": "blurple",
                "p2": "yellow-steel"
            }
        }

        Returns graph format (nodes + edges), same as /state endpoint.
        """
        data = request.get_json()
        # Validate required fields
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

        # Initialize game state with decks and seed
        state = initialize_game_state(decklists=decklists, seed=seed)

        # Process all log lines (rules engine handles the parsing)
        state = replay_log_lines(state, log_lines)

        # Format and return
        formatted_state = format_state_for_output(state)

        return jsonify(formatted_state)
