# Graphcana Quick Start

**Get running in 2 minutes.**

---

## Installation

### Prerequisites

- Python 3.13+
- Node.js 20+ (for frontend development)

### Clone & Setup

```bash
git clone <your-repo-url>
cd graphcana

# Backend
python -m venv .venv
.venv/bin/pip install -r requirements.txt

# Frontend (already built, skip if not developing UI)
cd lenses
npm install
npm run build
cd ..
```

---

## Run the Server

```bash
python server.py
```

Server starts at **http://localhost:8008**

---

## Use the UI

### Games Lens

**Browse and analyze saved games:**

```
http://localhost:8008/lenses/games
```

- List all saved games
- Click a game to load it
- Use navigation to step through log lines
- View Overview, Graph, Play, and Meta tabs

### Decks Lens

**Browse deck files:**

```
http://localhost:8008/lenses/decks
```

- List all `.dek` files in `data/decks/`
- Click a deck to view cards with images

---

## Test the API

### Generate a Game State

```bash
curl -X POST http://localhost:8008/generate-graph \
  -H "Content-Type: application/json" \
  -d '{
    "lines": ["s:t1", "i:simba-protective-cub", "pass"],
    "seed": 42,
    "decks": {"p1": "blurple", "p2": "yellow-steel"}
  }'
```

**Returns:** Game state graph as JSON

### List Games

```bash
curl http://localhost:8008/games
```

### Get a Specific Game

```bash
curl http://localhost:8008/games/5-test
```

### List Decks

```bash
curl http://localhost:8008/decks
```

---

## Create a Game

### 1. Create a Deck File

```bash
# Create data/decks/my-deck.dek
cat > data/decks/my-deck.dek <<EOF
4 Simba - Protective Cub
3 Elsa - Snow Queen
2 Beast - Hardheaded
# ... (60 cards total)
EOF
```

### 2. Create a Game Log

**Log syntax:**
```
s:t1              # Start turn 1
i:simba           # Ink simba
pass              # End turn

s:t2              # Start turn 2
p:elsa            # Play elsa
pass

s:t3              # Start turn 3
q:Elsa.7          # Quest with Elsa (played on line 7)
pass
```

**Actions:**
- `i:card` - Ink card
- `p:card` - Play card
- `q:instance` - Quest (instance = CardName.lineNumber)
- `c:attacker defender` - Challenge
- `s:song:singer` - Sing song
- `b:ability accept|decline` - Bag ability
- `pass` - End turn

### 3. Save to Database

```bash
curl -X POST http://localhost:8008/games \
  -H "Content-Type: application/json" \
  -d '{
    "gamename": "my-game",
    "lines": ["s:t1", "i:simba", "pass"],
    "seed": 42,
    "decks": {"p1": "my-deck", "p2": "blurple"}
  }'
```

### 4. Load in UI

```
http://localhost:8008/lenses/games
```

Click "my-game" to view.

---

## Development Workflow

### Making Backend Changes

1. Edit Python files in `rules_engine/`, `game_state/`, `log_parser/`, or `server/`
2. Restart Flask server (Ctrl+C, then `python server.py`)
3. Test with curl

### Making Frontend Changes

1. Edit Svelte files in `lenses/src/`
2. Rebuild: `cd lenses && npm run build`
3. Refresh browser (Flask auto-serves new `dist/`)

### Adding a Card

1. **Define ability** in `rules_engine/abilities/card_configs.py`
2. **Implement effect** in `rules_engine/abilities/common.py`
3. **Test** by adding to a log file and replaying

---

## Common Issues

### Port 8008 Already in Use

**Solution 1:** Kill the process using the port
```bash
lsof -ti:8008 | xargs kill
```

**Solution 2:** Change the port in `server.py`
```python
app.run(host='0.0.0.0', port=8009)  # Use 8009 instead
```

### Database Errors

**Reset database** (WARNING: deletes all saved games):
```bash
rm data/graphcana.db
python -c "from server.database import init_db; init_db()"
```

### Images Not Loading

**Check Flask is serving them:**
```bash
curl -I http://localhost:8008/card-image/simba-protective-cub
# Should return 302 redirect
```

**Rebuild frontend if still broken:**
```bash
cd lenses
rm -rf dist
npm run build
```

---

## Next Steps

**Learn More:**
- [README.md](./README.md) - Deep architecture dive
- [docs/README.md](./docs/README.md) - API reference
- [AGENT_BRIEFING.md](./AGENT_BRIEFING.md) - Code patterns
- [cards.impl.md](./cards.impl.md) - Card implementation status

**Deploy:**
- [DEPLOY.md](./DEPLOY.md) - Docker deployment guide

**Contribute:**
- Pick a card from `cards.impl.md` and implement it
- Add tests
- Update documentation

---

## Essential Commands

```bash
# Start server
python server.py

# Build frontend
cd lenses && npm run build

# Test API
curl http://localhost:8008/games

# Database stats
python -c "from server.database import get_db_stats; print(get_db_stats())"

# View logs
tail -f server.log  # (if logging configured)
```

---

**Questions?** See [DOCS.md](./DOCS.md) for full documentation index.
