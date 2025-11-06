"""
Save and load game routes.

Routes:
- POST /save-game - Save a game log to database
- GET /load-game/<gamename> - Load a game log from database
- GET /games - List all saved games
"""

from flask import request, jsonify
from pathlib import Path
import sys

# Add server directory to path for database imports
sys.path.insert(0, str(Path(__file__).parent.parent))

import database as db


# Path to games directory (kept for backward compatibility with parse_header)
GAMES_DIR = Path(__file__).parent.parent.parent / "data" / "games"

# Log file header format constants
HEADER_PREFIX = "# seed:"
DECK_SEPARATOR = ":"


def format_header(seed, decks):
    """
    Format a game log header line.

    Args:
        seed: Integer seed value
        decks: Dict mapping player names to deck names (e.g., {"p1": "blurple", "p2": "yellow-steel"})

    Returns:
        Formatted header string: "# seed:42 p1:blurple p2:yellow-steel\n"
    """
    deck_parts = [f"{player}{DECK_SEPARATOR}{deck}" for player, deck in decks.items()]
    return f"{HEADER_PREFIX}{seed} {' '.join(deck_parts)}\n"


def parse_header(header_line):
    """
    Parse a game log header line.

    Args:
        header_line: Header string like "# seed: 42 p1:blurple p2:yellow-steel"

    Returns:
        Tuple of (seed, decks) where seed is an int and decks is a dict

    Raises:
        ValueError: If header format is invalid
    """
    if not header_line.startswith(HEADER_PREFIX):
        raise ValueError(f"Header must start with '{HEADER_PREFIX}'")

    # Remove prefix and get the content
    content = header_line[len(HEADER_PREFIX):].strip()

    # Split into parts: first is seed, rest are player:deck pairs
    parts = content.split()
    if not parts:
        raise ValueError("Header missing seed value")

    # Try to parse as int, but keep as string if it fails (new seed format)
    try:
        seed = int(parts[0])
    except ValueError:
        seed = parts[0]  # Keep as string for new format (xxxxxxx.xxxxxxx.yy)

    # Parse player:deck pairs
    decks = {}
    for part in parts[1:]:
        if DECK_SEPARATOR not in part:
            continue
        player, deck = part.split(DECK_SEPARATOR, 1)
        decks[player] = deck

    return seed, decks


def register_save_game_routes(app):
    """Register save/load game routes with the Flask app."""

    @app.route("/games")
    def list_games_route():
        """
        List all available saved games.

        Returns JSON: {"games": ["game1.log", "game2.log", ...]}
        """
        try:
            games_data = db.list_games()
            # Add .log suffix for backward compatibility
            games = [game['name'] + '.log' for game in games_data]
            games.sort()
            return jsonify({"games": games})
        except Exception as e:
            return jsonify({"error": f"Failed to list games: {str(e)}"}), 500

    @app.route("/games", methods=["POST"])
    def create_game():
        """
        Create or update a game in the database.

        Request JSON:
        {
            "gamename": "my-game",
            "lines": ["s:t1", "i:card-name", "pass", ...],
            "seed": 42,
            "decks": {
                "p1": "blurple",
                "p2": "yellow-steel"
            }
        }

        Returns success/error status.
        """
        data = request.get_json()

        # Validate required fields
        if not data:
            return jsonify({"error": "Missing request body"}), 400

        if "gamename" not in data:
            return jsonify({"error": "Missing 'gamename' in request body"}), 400

        if "lines" not in data:
            return jsonify({"error": "Missing 'lines' in request body"}), 400

        if "seed" not in data:
            return jsonify({"error": "Missing 'seed' in request body"}), 400

        if "decks" not in data:
            return jsonify({"error": "Missing 'decks' in request body"}), 400

        gamename = data["gamename"]
        log_lines = data["lines"]
        seed = data["seed"]
        decks = data["decks"]

        if not isinstance(log_lines, list):
            return jsonify({"error": "'lines' must be a list"}), 400

        if not isinstance(decks, dict):
            return jsonify({"error": "'decks' must be a dict"}), 400

        if not isinstance(seed, (int, str)):
            return jsonify({"error": "'seed' must be an integer or string"}), 400

        # Security: validate gamename (no path traversal)
        if "/" in gamename or "\\" in gamename or ".." in gamename:
            return jsonify({"error": "Invalid gamename"}), 400

        # Remove .log suffix if present (database stores without suffix)
        if gamename.endswith('.log'):
            gamename = gamename[:-4]

        try:
            game_id = db.save_game(
                name=gamename,
                seed=str(seed),
                lines=log_lines,
                p1_deck=decks.get("p1", ""),
                p2_deck=decks.get("p2", "")
            )

            return jsonify({
                "success": True,
                "gamename": gamename,
                "game_id": game_id
            })

        except ValueError as e:
            # Deck not found or other validation error
            return jsonify({"error": str(e)}), 400
        except Exception as e:
            return jsonify({"error": f"Failed to save game: {str(e)}"}), 500

    @app.route("/games/<gamename>")
    def get_game(gamename):
        """
        Get a specific game from the database.

        Returns the same structure as save-game expects:
        {
            "gamename": "my-game",
            "lines": ["s:t1", "i:card-name", "pass", ...],
            "seed": 42,
            "decks": {
                "p1": "blurple",
                "p2": "yellow-steel"
            }
        }
        """
        # Security: validate gamename (no path traversal)
        if "/" in gamename or "\\" in gamename or ".." in gamename:
            return jsonify({"error": "Invalid gamename"}), 400

        # Remove .log suffix if present (database stores without suffix)
        if gamename.endswith('.log'):
            gamename = gamename[:-4]

        try:
            game = db.load_game(gamename)

            if not game:
                return jsonify({"error": f"Game not found: {gamename}"}), 404

            return jsonify({
                "gamename": game["name"],
                "lines": game["lines"],
                "seed": game["seed"],
                "decks": game["decks"]
            })

        except Exception as e:
            return jsonify({"error": f"Failed to load game: {str(e)}"}), 500

    @app.route("/games/<gamename>", methods=["DELETE"])
    def delete_game(gamename):
        """
        Delete a game from the database.
        """
        # Security: validate gamename (no path traversal)
        if "/" in gamename or "\\" in gamename or ".." in gamename:
            return jsonify({"error": "Invalid gamename"}), 400

        # Remove .log suffix if present (database stores without suffix)
        if gamename.endswith('.log'):
            gamename = gamename[:-4]

        try:
            success = db.delete_game(gamename)

            if not success:
                return jsonify({"error": f"Game not found: {gamename}"}), 404

            return jsonify({
                "success": True,
                "gamename": gamename
            })

        except Exception as e:
            return jsonify({"error": f"Failed to delete game: {str(e)}"}), 500
