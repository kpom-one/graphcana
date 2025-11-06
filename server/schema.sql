-- Graphcana SQLite Schema
-- Simple blob storage for game logs

CREATE TABLE IF NOT EXISTS decks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,           -- e.g., "blurple"
    cards_blob TEXT NOT NULL,            -- newline-delimited deck file content
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS games (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,           -- e.g., "42-main"
    seed TEXT NOT NULL,                   -- e.g., "012345d.42319ae.82" or "42"
    lines_blob TEXT NOT NULL,             -- newline-delimited: "s:t1\ni:card\npass"
    p1_deck_id INTEGER NOT NULL,
    p2_deck_id INTEGER NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    user_id TEXT,                         -- nullable, for future multi-user support
    FOREIGN KEY (p1_deck_id) REFERENCES decks(id),
    FOREIGN KEY (p2_deck_id) REFERENCES decks(id)
);
