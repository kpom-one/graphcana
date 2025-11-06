"""
Deck file serving routes.

Simple helper routes to serve deck files (.dek) from the data/decks directory.
This is NOT plumbed through the rest of the application - just a utility for views.
"""

from flask import jsonify, send_from_directory
from pathlib import Path


# Path to decks directory
DECKS_DIR = Path(__file__).parent.parent.parent / "data" / "decks"


def register_deck_routes(app):
    """Register deck-serving routes with the Flask app."""

    @app.route("/decks")
    def list_decks():
        """
        Load all decks (in ./data/decks).

        Returns JSON: {"decks": ["deck1.dek", "deck2.dek", ...]}
        """
        if not DECKS_DIR.exists():
            return jsonify({"decks": []})

        decks = []
        for deck_file in DECKS_DIR.glob("*.dek"):
            decks.append(deck_file.name)

        decks.sort()
        return jsonify({"decks": decks})

    @app.route("/decks/<filename>")
    def get_deck(filename):
        """
        Load a single deck: parse and provide a list back to the user.

        Returns JSON with parsed deck list:
        {
            "name": "deck-name",
            "cards": [
                {"count": 3, "name": "Card Name"},
                {"count": 4, "name": "Another Card"},
                ...
            ],
            "total": 60
        }
        """
        # Security: only allow .dek files
        if not filename.endswith(".dek"):
            return jsonify({"error": "Invalid file type"}), 400

        # Security: prevent path traversal
        if "/" in filename or "\\" in filename or ".." in filename:
            return jsonify({"error": "Invalid filename"}), 400

        deck_path = DECKS_DIR / filename
        if not deck_path.exists():
            return jsonify({"error": "Deck not found"}), 404

        # Parse the deck file
        cards = []
        total_count = 0

        with open(deck_path, 'r') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue

                # Format: "3 Card Name - Title"
                parts = line.split(' ', 1)
                if len(parts) == 2:
                    try:
                        count = int(parts[0])
                        card_name = parts[1]
                        cards.append({
                            "count": count,
                            "name": card_name
                        })
                        total_count += count
                    except ValueError:
                        # Skip malformed lines
                        continue

        return jsonify({
            "name": filename.replace('.dek', ''),
            "cards": cards,
            "total": total_count
        })
