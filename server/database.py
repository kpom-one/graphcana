"""
Database module for SQLite storage.

Handles:
- Connection management
- Schema initialization
- Game and deck CRUD operations
"""

import sqlite3
from pathlib import Path
from typing import Optional, List, Dict, Any
from contextlib import contextmanager


# Database file location
DB_DIR = Path(__file__).parent.parent / "data"
DB_PATH = DB_DIR / "graphcana.db"
SCHEMA_PATH = Path(__file__).parent / "schema.sql"


def init_db(db_path: Optional[Path] = None) -> None:
    """
    Initialize the database schema.

    Creates all tables if they don't exist.
    Safe to call multiple times (idempotent).

    Args:
        db_path: Optional custom database path (defaults to DB_PATH)
    """
    if db_path is None:
        db_path = DB_PATH

    # Ensure database directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Read schema SQL
    if not SCHEMA_PATH.exists():
        raise FileNotFoundError(f"Schema file not found: {SCHEMA_PATH}")

    schema_sql = SCHEMA_PATH.read_text()

    # Connect and execute schema
    conn = sqlite3.connect(db_path)
    try:
        # Enable WAL mode for better concurrency
        conn.execute("PRAGMA journal_mode=WAL")

        # Enable foreign keys
        conn.execute("PRAGMA foreign_keys=ON")

        # Execute schema
        conn.executescript(schema_sql)
        conn.commit()

        print(f"✓ Database initialized at {db_path}")
    finally:
        conn.close()


@contextmanager
def get_db(db_path: Optional[Path] = None):
    """
    Context manager for database connections.

    Usage:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM games")

    Args:
        db_path: Optional custom database path (defaults to DB_PATH)

    Yields:
        sqlite3.Connection
    """
    if db_path is None:
        db_path = DB_PATH

    conn = sqlite3.connect(db_path)

    # Enable foreign keys
    conn.execute("PRAGMA foreign_keys=ON")

    # Return rows as dict-like objects
    conn.row_factory = sqlite3.Row

    try:
        yield conn
    finally:
        conn.close()


# ============================================================================
# Deck Operations
# ============================================================================

def save_deck(name: str, cards_content: str) -> int:
    """
    Save a deck to the database.

    If deck with this name exists, it will be updated.

    Args:
        name: Deck name (e.g., "blurple")
        cards_content: Deck file content (newline-delimited)

    Returns:
        Deck ID (int)
    """
    with get_db() as conn:
        cursor = conn.cursor()

        # Check if deck exists
        cursor.execute("SELECT id FROM decks WHERE name = ?", (name,))
        row = cursor.fetchone()

        if row:
            # Update existing deck
            deck_id = row['id']
            cursor.execute("""
                UPDATE decks SET cards_blob = ? WHERE id = ?
            """, (cards_content, deck_id))
        else:
            # Insert new deck
            cursor.execute("""
                INSERT INTO decks (name, cards_blob)
                VALUES (?, ?)
            """, (name, cards_content))
            deck_id = cursor.lastrowid

        conn.commit()
        return deck_id


def load_deck(name: str) -> Optional[Dict[str, Any]]:
    """
    Load a deck from the database.

    Args:
        name: Deck name

    Returns:
        Dict with keys: id, name, cards_content
        Returns None if deck not found
    """
    with get_db() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT id, name, cards_blob, created_at
            FROM decks
            WHERE name = ?
        """, (name,))

        row = cursor.fetchone()
        if not row:
            return None

        return {
            "id": row['id'],
            "name": row['name'],
            "cards_content": row['cards_blob'],
            "created_at": row['created_at']
        }


def get_deck_id(name: str) -> Optional[int]:
    """
    Get deck ID by name.

    Args:
        name: Deck name

    Returns:
        Deck ID or None if not found
    """
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM decks WHERE name = ?", (name,))
        row = cursor.fetchone()
        return row['id'] if row else None


def list_decks() -> List[Dict[str, Any]]:
    """
    List all decks.

    Returns:
        List of dicts with deck metadata
    """
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, name, created_at
            FROM decks
            ORDER BY name ASC
        """)
        return [dict(row) for row in cursor.fetchall()]


# ============================================================================
# Game Operations
# ============================================================================

def save_game(
    name: str,
    seed: str,
    lines: List[str],
    p1_deck: str,
    p2_deck: str,
    user_id: Optional[str] = None
) -> int:
    """
    Save a game to the database.

    If game with this name exists, it will be updated.

    Args:
        name: Game name (unique identifier)
        seed: Seed value (int or string)
        lines: List of log lines
        p1_deck: Player 1 deck name
        p2_deck: Player 2 deck name
        user_id: Optional user ID for multi-user support

    Returns:
        Game ID (int)

    Raises:
        ValueError: If deck names don't exist in database
    """
    # Get deck IDs
    p1_deck_id = get_deck_id(p1_deck)
    p2_deck_id = get_deck_id(p2_deck)

    if p1_deck_id is None:
        raise ValueError(f"Deck not found: {p1_deck}")
    if p2_deck_id is None:
        raise ValueError(f"Deck not found: {p2_deck}")

    # Convert lines list to newline-delimited blob
    lines_blob = '\n'.join(lines)

    with get_db() as conn:
        cursor = conn.cursor()

        # Check if game exists
        cursor.execute("SELECT id FROM games WHERE name = ?", (name,))
        row = cursor.fetchone()

        if row:
            # Update existing game
            game_id = row['id']
            cursor.execute("""
                UPDATE games
                SET seed = ?, lines_blob = ?, p1_deck_id = ?, p2_deck_id = ?, user_id = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (seed, lines_blob, p1_deck_id, p2_deck_id, user_id, game_id))
        else:
            # Insert new game
            cursor.execute("""
                INSERT INTO games (name, seed, lines_blob, p1_deck_id, p2_deck_id, user_id)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (name, seed, lines_blob, p1_deck_id, p2_deck_id, user_id))
            game_id = cursor.lastrowid

        conn.commit()
        return game_id


def load_game(name: str) -> Optional[Dict[str, Any]]:
    """
    Load a game from the database.

    Args:
        name: Game name

    Returns:
        Dict with keys: name, seed, lines, decks (dict with p1/p2), created_at, updated_at, user_id
        Returns None if game not found
    """
    with get_db() as conn:
        cursor = conn.cursor()

        # Get game with deck names
        cursor.execute("""
            SELECT
                g.id,
                g.name,
                g.seed,
                g.lines_blob,
                g.created_at,
                g.updated_at,
                g.user_id,
                d1.name as p1_deck,
                d2.name as p2_deck
            FROM games g
            JOIN decks d1 ON g.p1_deck_id = d1.id
            JOIN decks d2 ON g.p2_deck_id = d2.id
            WHERE g.name = ?
        """, (name,))

        row = cursor.fetchone()
        if not row:
            return None

        # Convert blob to lines list
        lines = row['lines_blob'].split('\n') if row['lines_blob'] else []

        return {
            "name": row['name'],
            "seed": row['seed'],
            "lines": lines,
            "decks": {
                "p1": row['p1_deck'],
                "p2": row['p2_deck']
            },
            "created_at": row['created_at'],
            "updated_at": row['updated_at'],
            "user_id": row['user_id']
        }


def delete_game(name: str) -> bool:
    """
    Delete a game from the database.

    Args:
        name: Game name

    Returns:
        True if game was deleted, False if not found
    """
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM games WHERE name = ?", (name,))
        conn.commit()
        return cursor.rowcount > 0


def list_games(user_id: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    List all games.

    Args:
        user_id: Optional filter by user_id

    Returns:
        List of dicts with game metadata
    """
    with get_db() as conn:
        cursor = conn.cursor()

        if user_id is not None:
            cursor.execute("""
                SELECT
                    g.name,
                    g.seed,
                    g.created_at,
                    g.updated_at,
                    g.user_id,
                    d1.name as p1_deck,
                    d2.name as p2_deck
                FROM games g
                JOIN decks d1 ON g.p1_deck_id = d1.id
                JOIN decks d2 ON g.p2_deck_id = d2.id
                WHERE g.user_id = ?
                ORDER BY g.updated_at DESC
            """, (user_id,))
        else:
            cursor.execute("""
                SELECT
                    g.name,
                    g.seed,
                    g.created_at,
                    g.updated_at,
                    g.user_id,
                    d1.name as p1_deck,
                    d2.name as p2_deck
                FROM games g
                JOIN decks d1 ON g.p1_deck_id = d1.id
                JOIN decks d2 ON g.p2_deck_id = d2.id
                ORDER BY g.updated_at DESC
            """)

        return [dict(row) for row in cursor.fetchall()]


def delete_game(name: str) -> bool:
    """
    Delete a game.

    Args:
        name: Game name

    Returns:
        True if deleted, False if not found
    """
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM games WHERE name = ?", (name,))
        conn.commit()
        return cursor.rowcount > 0


def load_games_by_seed(seed: str) -> List[Dict[str, Any]]:
    """
    Load all games with a given seed.

    Args:
        seed: Seed value (string)

    Returns:
        List of game dicts (same format as load_game)
    """
    with get_db() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                g.name,
                g.seed,
                g.lines_blob,
                g.created_at,
                g.updated_at,
                g.user_id,
                d1.name as p1_deck,
                d2.name as p2_deck
            FROM games g
            JOIN decks d1 ON g.p1_deck_id = d1.id
            JOIN decks d2 ON g.p2_deck_id = d2.id
            WHERE g.seed = ?
            ORDER BY g.created_at ASC
        """, (seed,))

        games = []
        for row in cursor.fetchall():
            lines = row['lines_blob'].split('\n') if row['lines_blob'] else []
            games.append({
                "name": row['name'],
                "seed": row['seed'],
                "lines": lines,
                "decks": {
                    "p1": row['p1_deck'],
                    "p2": row['p2_deck']
                },
                "created_at": row['created_at'],
                "updated_at": row['updated_at'],
                "user_id": row['user_id']
            })

        return games


# ============================================================================
# Database Utilities
# ============================================================================

def get_db_stats() -> Dict[str, int]:
    """
    Get database statistics.

    Returns:
        Dict with table row counts
    """
    with get_db() as conn:
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) as count FROM games")
        game_count = cursor.fetchone()['count']

        cursor.execute("SELECT COUNT(*) as count FROM decks")
        deck_count = cursor.fetchone()['count']

        return {
            "games": game_count,
            "decks": deck_count
        }
