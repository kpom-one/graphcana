# Graphcana - Task Runner
# Install just: brew install just (or cargo install just)
# Usage: just <command>

# Default recipe (runs when you type "just")
default:
    @just --list

# ============================================================================
# Database Operations
# ============================================================================

# Initialize database (create schema)
db-init:
    .venv/bin/python -c "from server.database import init_db; init_db()"

# Migrate flat files to SQLite (dry run)
db-migrate-dry:
    .venv/bin/python scripts/migrate_to_sqlite.py

# Migrate flat files to SQLite (actually do it)
db-migrate:
    .venv/bin/python scripts/migrate_to_sqlite.py --execute

# Reset database (delete and re-migrate)
db-reset:
    .venv/bin/python scripts/migrate_to_sqlite.py --execute --force

# Show database stats
db-stats:
    .venv/bin/python -c "from server.database import get_db_stats; print(get_db_stats())"

# Backup database
db-backup:
    #!/usr/bin/env bash
    BACKUP_DIR="backups"
    mkdir -p $BACKUP_DIR
    cp data/graphcana.db "$BACKUP_DIR/graphcana-$(date +%Y%m%d-%H%M%S).db"
    echo "✓ Backed up to $BACKUP_DIR/"

# ============================================================================
# Server Operations
# ============================================================================

# Run the server (production mode)
run:
    .venv/bin/python run.py

# Run the server with auto-reload (development mode)
dev:
    FLASK_ENV=development .venv/bin/python run.py

# ============================================================================
# Frontend Operations
# ============================================================================

# Build frontend (production)
build:
    cd lenses && npm run build

# Install frontend dependencies
install:
    cd lenses && npm install

# Build frontend in watch mode (development)
dev-frontend:
    cd lenses && npm run dev

# ============================================================================
# Testing & Quality
# ============================================================================

# Run tests (when they exist)
test:
    cd tests && ../.venv/bin/python test.py test

# ============================================================================
# Deployment & Setup
# ============================================================================

# First-time setup (install everything)
setup:
    @echo "Setting up Graphcana..."
    python -m venv .venv
    .venv/bin/pip install -r requirements.txt
    cd lenses && npm install
    @echo "✓ Setup complete! Run 'just db-migrate' to initialize database"

# Full rebuild (frontend + database)
rebuild: build db-reset
    @echo "✓ Full rebuild complete"

# Clean generated files
clean:
    rm -rf lenses/dist
    rm -rf __pycache__
    rm -rf **/__pycache__
    rm -f data/graphcana.db*
    @echo "✓ Cleaned"
