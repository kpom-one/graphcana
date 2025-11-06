#!/usr/bin/env python3
"""
Migrate flat file games and decks to SQLite database.

Usage:
    python scripts/migrate_to_sqlite.py               # Dry run (preview only)
    python scripts/migrate_to_sqlite.py --execute     # Actually migrate
    python scripts/migrate_to_sqlite.py --force       # Overwrite existing DB

This script:
1. Initializes the database
2. Migrates all .dek files from data/decks/
3. Migrates all .log files from data/games/
4. Validates migration
"""

import sys
import argparse
from pathlib import Path

# Add parent directory to path so we can import server modules
sys.path.insert(0, str(Path(__file__).parent.parent))

from server.database import (
    init_db, save_deck, save_game, load_deck, load_game,
    get_db_stats, DB_PATH
)
from server.routes.save_game import parse_header

# Paths
GAMES_DIR = Path(__file__).parent.parent / "data" / "games"
DECKS_DIR = Path(__file__).parent.parent / "data" / "decks"


def migrate_deck(deck_file: Path, dry_run: bool = True) -> dict:
    """
    Migrate a single deck file to the database.

    Args:
        deck_file: Path to .dek file
        dry_run: If True, don't actually save (just validate)

    Returns:
        Dict with migration result
    """
    result = {
        "file": deck_file.name,
        "success": False,
        "error": None,
        "deck_name": None
    }

    try:
        # Read deck file
        with open(deck_file, 'r') as f:
            cards_content = f.read().strip()

        if not cards_content:
            result["error"] = "Empty file"
            return result

        # Deck name is filename without .dek extension
        deck_name = deck_file.stem

        result["deck_name"] = deck_name

        # Save to database (if not dry run)
        if not dry_run:
            deck_id = save_deck(
                name=deck_name,
                cards_content=cards_content
            )

            # Validate by loading back
            loaded = load_deck(deck_name)
            if not loaded:
                result["error"] = "Failed to load after save"
                return result

            if loaded["cards_content"] != cards_content:
                result["error"] = "Content mismatch after save"
                return result

        result["success"] = True
        return result

    except Exception as e:
        result["error"] = f"Unexpected error: {str(e)}"
        return result


def migrate_game(log_file: Path, dry_run: bool = True) -> dict:
    """
    Migrate a single log file to the database.

    Args:
        log_file: Path to .log file
        dry_run: If True, don't actually save (just validate)

    Returns:
        Dict with migration result
    """
    result = {
        "file": log_file.name,
        "success": False,
        "error": None,
        "game_name": None,
        "line_count": 0
    }

    try:
        # Read file
        with open(log_file, 'r') as f:
            lines = f.readlines()

        if not lines:
            result["error"] = "Empty file"
            return result

        # Parse header
        try:
            seed, decks = parse_header(lines[0].strip())
        except (ValueError, IndexError) as e:
            result["error"] = f"Invalid header: {str(e)}"
            return result

        # Get log lines (skip header)
        log_lines = [line.rstrip('\n') for line in lines[1:]]

        # Game name is filename without .log extension
        game_name = log_file.stem

        result["game_name"] = game_name
        result["line_count"] = len(log_lines)

        # Save to database (if not dry run)
        if not dry_run:
            try:
                game_id = save_game(
                    name=game_name,
                    seed=str(seed),
                    lines=log_lines,
                    p1_deck=decks.get("p1", ""),
                    p2_deck=decks.get("p2", ""),
                )

                # Validate by loading back
                loaded = load_game(game_name)
                if not loaded:
                    result["error"] = "Failed to load after save"
                    return result

                if loaded["lines"] != log_lines:
                    result["error"] = f"Line count mismatch: {len(loaded['lines'])} != {len(log_lines)}"
                    return result

            except ValueError as e:
                result["error"] = str(e)
                return result

        result["success"] = True
        return result

    except Exception as e:
        result["error"] = f"Unexpected error: {str(e)}"
        return result


def main():
    parser = argparse.ArgumentParser(description="Migrate flat file games to SQLite")
    parser.add_argument(
        "--execute",
        action="store_true",
        help="Actually execute migration (default is dry-run)"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Delete existing database and start fresh"
    )

    args = parser.parse_args()

    dry_run = not args.execute

    print("=" * 60)
    print("Graphcana: Flat File → SQLite Migration")
    print("=" * 60)

    # Check if database exists
    if DB_PATH.exists():
        if args.force:
            print(f"⚠️  Deleting existing database: {DB_PATH}")
            DB_PATH.unlink()
        elif not dry_run:
            print(f"❌ Database already exists: {DB_PATH}")
            print("   Use --force to overwrite")
            sys.exit(1)

    # Initialize database
    if not dry_run:
        print(f"\n📦 Initializing database: {DB_PATH}")
        init_db()
    else:
        print(f"\n🔍 DRY RUN MODE (use --execute to actually migrate)")
        print(f"   Database would be created at: {DB_PATH}")

    # ========================================================================
    # Migrate Decks
    # ========================================================================

    if not DECKS_DIR.exists():
        print(f"\n⚠️  Decks directory not found: {DECKS_DIR}")
    else:
        deck_files = list(DECKS_DIR.glob("*.dek"))

        if not deck_files:
            print(f"\n⚠️  No .dek files found in {DECKS_DIR}")
        else:
            print(f"\n📂 Migrating {len(deck_files)} deck files...")
            print()

            deck_results = []
            for deck_file in sorted(deck_files):
                result = migrate_deck(deck_file, dry_run=dry_run)
                deck_results.append(result)

                status = "✓" if result["success"] else "✗"
                deck_name = result["deck_name"] or "???"

                if result["success"]:
                    print(f"  {status} {deck_file.name:30} → {deck_name}")
                else:
                    print(f"  {status} {deck_file.name:30} → ERROR: {result['error']}")

            # Summary for decks
            deck_success = sum(1 for r in deck_results if r["success"])
            deck_fail = len(deck_results) - deck_success
            print(f"\n  ✓ Decks migrated: {deck_success}")
            if deck_fail > 0:
                print(f"  ✗ Failed: {deck_fail}")

    # ========================================================================
    # Migrate Games
    # ========================================================================

    if not GAMES_DIR.exists():
        print(f"\n❌ Games directory not found: {GAMES_DIR}")
        sys.exit(1)

    log_files = list(GAMES_DIR.glob("*.log"))

    if not log_files:
        print(f"\n⚠️  No .log files found in {GAMES_DIR}")
    else:
        print(f"\n📂 Migrating {len(log_files)} game files...")
        print()

        game_results = []
        for log_file in sorted(log_files):
            result = migrate_game(log_file, dry_run=dry_run)
            game_results.append(result)

            status = "✓" if result["success"] else "✗"
            game_name = result["game_name"] or "???"
            line_count = result["line_count"]

            if result["success"]:
                print(f"  {status} {log_file.name:30} → {game_name:20} ({line_count:3} lines)")
            else:
                print(f"  {status} {log_file.name:30} → ERROR: {result['error']}")

        # Summary for games
        game_success = sum(1 for r in game_results if r["success"])
        game_fail = len(game_results) - game_success
        print(f"\n  ✓ Games migrated: {game_success}")
        if game_fail > 0:
            print(f"  ✗ Failed: {game_fail}")

    # ========================================================================
    # Final Summary
    # ========================================================================

    print()
    print("=" * 60)

    if not dry_run:
        # Show database stats
        stats = get_db_stats()
        print("Database contents:")
        print(f"  - Decks: {stats['decks']}")
        print(f"  - Games: {stats['games']}")
        print()
        print("✅ Migration complete!")
        print(f"\n📍 Database: {DB_PATH}")
    else:
        print("💡 This was a DRY RUN. Use --execute to actually migrate.")

    print("=" * 60)


if __name__ == "__main__":
    main()
