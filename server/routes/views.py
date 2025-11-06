"""
View routes for serving the Lenses SPA.

These routes serve the Lenses single-page application (Svelte):
- / : Redirects to /lenses
- /lenses : Lenses SPA root
- /lenses/games : Games lens - browse and analyze saved games
- /lenses/games/<game>/<tab> : Specific game view with tabs
- /lenses/decks : Decks lens - browse deck contents
- /assets/<filename> : Serve Lenses SPA assets (JS/CSS bundles)
"""

from flask import send_from_directory, redirect, Response
from rules_engine.cards.card_lookup import get_card, normalize_card_name
from pathlib import Path
import urllib.request

# Paths to directories
LENSES_DIR = Path(__file__).parent.parent.parent / "lenses" / "dist"

def register_view_routes(app):
    """Register all view routes with the Flask app."""

    # Check if request wants JSON (API) or HTML (SPA view)
    from flask import request as flask_request

    @app.route("/")
    def index():
        """Redirect root to /lenses."""
        return redirect("/lenses", code=301)

    @app.route("/lenses")
    @app.route("/lenses/")
    def lenses_index():
        """Serve the Lenses SPA index."""
        return send_from_directory(LENSES_DIR, "index.html")

    @app.route("/lenses/games")
    @app.route("/lenses/games/<game>")
    @app.route("/lenses/games/<game>/<tab>")
    def games_view(game=None, tab=None):
        """Serve the Lenses SPA for games routes."""
        return send_from_directory(LENSES_DIR, "index.html")

    @app.route("/lenses/decks")
    def decks_view():
        """Serve the Lenses SPA for decks route."""
        return send_from_directory(LENSES_DIR, "index.html")

    @app.route("/assets/<path:filename>")
    def serve_lenses_assets(filename):
        """Serve Lenses SPA assets (JS/CSS bundles)."""
        return send_from_directory(LENSES_DIR / "assets", filename)

    @app.route("/<path:filename>")
    def serve_lenses_static(filename):
        """Serve static files from Lenses dist (e.g., back.png, loading.png)."""
        # Only serve actual files that exist, not catch-all routes
        file_path = LENSES_DIR / filename
        if file_path.exists() and file_path.is_file():
            return send_from_directory(LENSES_DIR, filename)
        # If file doesn't exist, return 404 to allow other routes to handle
        return "", 404

    @app.route("/lib/<path:filename>")
    def serve_lib(filename):
        """Serve library files (JS/CSS)."""
        return send_from_directory("visualizer/lib", filename)

    @app.route("/data/<path:filename>")
    def serve_data(filename):
        """Serve data files (like card backs)."""
        return send_from_directory("data", filename)

    @app.route("/card-image/<card_name>")
    def get_card_image_proxy(card_name):
        """
        Proxy endpoint for card images by card name.
        Actually fetches and returns the image bytes.
        """
        normalized_name = normalize_card_name(card_name)
        card = get_card(normalized_name)

        if not card:
            # Return 404 if card not found
            return "", 404

        image_url = card.image()
        if not image_url:
            # Return 404 if no image found
            return "", 404

        # Fetch the actual image and proxy it
        try:
            req = urllib.request.Request(image_url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=10) as response:
                image_data = response.read()
                content_type = response.headers.get('Content-Type', 'image/avif')

                # Return the image with proper content type
                return Response(
                    image_data,
                    mimetype=content_type,
                    headers={
                        'Cache-Control': 'public, max-age=86400',  # Cache for 1 day
                        'Access-Control-Allow-Origin': '*'  # Allow CORS
                    }
                )
        except Exception as e:
            print(f"Failed to fetch image for {card_name}: {e}")
            return "", 404
