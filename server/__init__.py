"""
Server module for Graphcana.

This module creates and configures the Flask application with all routes.
"""

from flask import Flask
from rules_engine import load_card_database
from . import database as db

# Register all route modules
from .routes.views import register_view_routes
from .routes.decks import register_deck_routes
from .routes.generate_graph import register_generate_graph_routes
from .routes.game_tree import register_game_tree_routes
from .routes.save_game import register_save_game_routes
from .routes.metagraph import register_metagraph_routes
from .routes import decision_tree

def create_app():
    """
    Create and configure the Flask application.

    Returns:
        Flask: Configured Flask application
    """
    app = Flask(__name__)

    # Initialize database (create tables if they don't exist)
    db.init_db()

    # Load card database on startup
    load_card_database()

    # Register API routes FIRST (they must be more specific than catch-all view routes)
    register_deck_routes(app)
    register_generate_graph_routes(app)
    register_game_tree_routes(app)
    register_save_game_routes(app)
    register_metagraph_routes(app)
    app.register_blueprint(decision_tree.bp)

    # Register view routes LAST (they have catch-all patterns)
    register_view_routes(app)

    return app


# Create the app instance
app = create_app()


__all__ = ["app", "create_app"]
