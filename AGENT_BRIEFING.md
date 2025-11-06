# Agent Briefing: Graphcana

**Project:** Graph-native game state engine for Disney Lorcana TCG
**Language:** Python 3.13, JavaScript (Svelte)
**Key Tech:** NetworkX, Flask, Svelte, SQLite
**Documentation:** See [DOCS.md](./DOCS.md) for complete index

---

## Quick Orientation

### What is Graphcana?

A **graph-native game state engine** for Disney Lorcana where:
- **Game state = NetworkX MultiDiGraph**
- **Nodes = Players, cards, zones, abilities**
- **Edges = Relationships (owned_by) + Actions (can_quest, can_play)**

### Why Graph-Native?

1. **ML-Ready**: Direct GNN integration, no conversion needed
2. **Natural Representation**: Game IS a graph (ownership, location, actions)
3. **Query-Based**: `state.get_cards_in_zone()` instead of nested dict traversal
4. **Action Space**: Legal moves = graph edges

---

## Current Status (2025-11-03)

### ✅ Working Features

- **Game Log Replay**: Parse logs, replay to any line
- **Lenses UI**: Games browser, Decks browser (Svelte SPA)
- **HTTP API**: `/generate-graph`, `/games`, `/decks` endpoints
- **Database Persistence**: SQLite storage for games
- **Card Images**: High-quality rendering (fixed pixelation issue)
- **22/34 Cards Implemented**: See `cards.impl.md` for status

### 🚧 In Progress

- **Graph Visualization**: Basic vis.js implementation (needs polish)
- **Play Tab**: Renders game board state (functional)
- **Meta Tab**: Metagraph exploration (experimental)

### 📋 Planned

- **Singing System**: Unlocks 3 cards
- **Shift System**: Unlocks 2 cards
- **Activated Abilities**: Dumbo, Monstro
- **ML Tooling**: GNN export, training data pipeline

---

## Documentation Map

| Need | Document | Path |
|------|----------|------|
| **Architecture overview** | README.md | [Link](./README.md) |
| **API reference** | docs/README.md | [Link](./docs/README.md) |
| **Deployment** | DEPLOY.md | [Link](./DEPLOY.md) |
| **Card status** | cards.impl.md | [Link](./cards.impl.md) |
| **All docs index** | DOCS.md | [Link](./DOCS.md) |

---

## Project Structure

```
graphcana/
├── rules_engine/          # Pure game logic (can_quest, execute_play)
│   ├── conditions/        # Legal action checks
│   ├── effects/           # Action execution (mutates state)
│   ├── abilities/         # Card-specific logic
│   ├── queries/           # Game state queries
│   ├── card_lookup.py     # Card database access
│   └── game_init.yaml     # Initial game state configuration
│
├── game_state/            # Graph state management
│   └── graph_state.py     # GraphGameState class
│
├── log_parser/            # Log format interpreter
│   └── orchestrator.py    # Game flow orchestration
│
├── lenses/                # Svelte-based UI
│   ├── src/
│   │   ├── App.svelte    # Root component with routing
│   │   ├── lenses/       # Top-level views (Games, Decks)
│   │   ├── components/   # Reusable components (tabs, previews)
│   │   └── lib/          # Utilities (API client, graph config)
│   └── dist/             # Built files (served by Flask)
│
├── server/                # Flask API
│   ├── __init__.py       # App factory
│   ├── routes/           # Modular route handlers
│   └── database.py       # SQLite helpers
│
├── data/                  # Game logs, decks, SQLite DB
│   ├── graphcana.db      # SQLite database
│   └── decks/            # .dek files
│
└── docs/                  # Documentation
    └── technical/         # Deep dives (image quality, etc.)
```

**Dependency Flow:**
```
log_parser → game_state → rules_engine → constants
     │
     └─> server.py (HTTP wrapper)
             │
             └─> lenses/ (Svelte UI)
```

---

## Code Style & Conventions

### Naming Conventions

- **Instance IDs**: `CardName.lineNumber` (e.g., `Beast.27`)
- **Node IDs**: `type:identifier` (e.g., `player:p1`, `character:Beast.27`)
- **Zone names**: `hand`, `deck`, `play`, `discard`, `inkwell`, `lore`
- **Edge types**: `owned_by`, `in_zone`, `can_quest`, `can_play`, etc.

### File Organization

- **One route per file**: `server/routes/generate_graph.py`
- **Abilities in registry**: `rules_engine/abilities/card_configs.py`
- **Pure functions**: All `rules_engine/` functions take `state` as first arg
- **Svelte components**: One component per file, colocated styles

### Testing Philosophy

- **Test via curl first**: Fastest feedback loop
- **Use existing logs**: Don't create arbitrary test cases
- **State is nuanced**: Ink, hand contents, deck order matter
- **UI testing secondary**: After API works

---

## Important Patterns

### 1. Three-Layer Architecture

```
┌──────────────────┐
│  log_parser/     │  Orchestrates game flow
│  orchestrator.py │  parse_action("q:Beast", state, "p1")
└────────┬─────────┘
         │
    ┌────┴────┬──────────┐
    ▼         ▼          ▼
┌─────────┐ ┌────────┐ ┌────────┐
│  game_  │ │ rules_ │ │constants│
│  state  │ │ engine │ │        │
└─────────┘ └────────┘ └────────┘
```

- **rules_engine**: Pure functions, no state
- **game_state**: Graph operations, queries
- **log_parser**: Calls rules_engine, queries state

### 2. Action Edge Pattern

**After any state mutation:**
```python
# Mutation
state.exert_card("Beast.27")

# ALWAYS recompute action edges
state.update_action_edges()

# Action edges now reflect new legal moves
```

**Why:** Action edges = derived state, must stay in sync with base state.

### 3. Instance ID Tracking

**Cards get unique IDs when played:**
```python
# Log line number becomes instance ID
instance_id = f"{card_name}.{line_number}"
# e.g., "Beast.27" = Beast played on line 27
```

**Use instance ID, not card name:**
```python
# GOOD
execute_quest(state, "p1", "Beast.27")

# BAD (ambiguous if multiple Beasts)
execute_quest(state, "p1", "Beast")
```

### 4. Graph State is Single Source of Truth

**DON'T keep parallel state:**
```python
# BAD
player_lore = 5
state.set_player_lore("p1", player_lore)
```

**DO query the graph:**
```python
# GOOD
state.add_lore("p1", 2)
current_lore = state.get_player_lore("p1")
```

---

## Common Tasks

### Adding a New Card

1. **Define ability** in `rules_engine/abilities/card_configs.py`:
```python
CARD_ABILITIES = {
    "Beast - Hardheaded": {
        "trigger": "on_play",
        "effect": "deal_damage",
        "params": {"damage": 2, "target": "chosen_character"},
        "optional": False
    }
}
```

2. **Implement effect** in `rules_engine/abilities/common.py`:
```python
def effect_deal_damage(state, player_id, params):
    target = params.get("target")
    damage = params.get("damage", 0)
    if target:
        state.damage_card(target, damage)
    return True
```

3. **Test**:
```bash
# Add to test log
echo "p:beast-hardheaded target:Maleficent.15" >> data/logs/test.log

# Replay
curl http://localhost:8008/state?line=50
```

### Adding an API Endpoint

1. **Create route** in `server/routes/`:
```python
# server/routes/my_endpoint.py
from flask import Blueprint, jsonify

bp = Blueprint('my_endpoint', __name__)

@bp.route('/my-endpoint')
def my_endpoint():
    return jsonify({"message": "Hello"})
```

2. **Register** in `server/__init__.py`:
```python
from server.routes import my_endpoint
app.register_blueprint(my_endpoint.bp)
```

3. **Test**:
```bash
curl http://localhost:8008/my-endpoint
```

### Frontend Changes

**After editing Svelte components:**
```bash
cd lenses
npm run build
# Refresh browser (Flask serves dist/)
```

**Files to edit:**
- `lenses/src/components/` - Reusable components
- `lenses/src/lenses/` - Top-level views (Games, Decks)
- `lenses/src/lib/` - Utilities (API client, graph config)

### Testing Changes

**DO:**
```bash
# Test API directly (fastest)
curl -X POST http://localhost:8008/generate-graph \
  -H "Content-Type: application/json" \
  -d '{"lines": ["s:t1", "pass"], "seed": 42, "decks": {"p1": "blurple", "p2": "yellow-steel"}}'
```

**DON'T:**
- Create arbitrary test logs
- Assume game state is simple
- Skip testing API before UI

---

## Rules of Engagement

### Server Management

- **NEVER kill processes** (no `kill`, `pkill`, `killall`, etc.)
- User manages Flask server on port 8008
- Only test via `curl` commands
- If server needs restarting, **ASK the user** - never do it yourself

### Code Changes

- **Read files before editing** - Use Read tool first
- **Test before committing** - curl test API, then UI
- **Build frontend after changes** - `cd lenses && npm run build`
- **Update docs when adding features** - Keep DOCS.md current

### Testing

- **Use existing logs** - Don't create arbitrary test data
- **curl first, UI second** - Fastest feedback loop
- **Check edge cases** - Ink costs, summoning sickness, exerted cards

---

## Quick Reference

### Essential Commands

```bash
# Backend
python server.py                    # Start Flask
curl http://localhost:8008/games    # Test API

# Frontend
cd lenses && npm run build          # Build Svelte

# Database
just db-stats                       # Show DB info
just db-backup                      # Backup DB

# Docker
docker-compose up -d                # Start services
docker-compose logs -f              # View logs
```

### Log DSL Syntax

```
s:t<N>                # Start turn N
i:<card>              # Ink card
p:<card> [params]     # Play card
q:<instance>          # Quest with card
c:<attacker> <defender>  # Challenge
s:<song>:<singer>     # Sing song
b:<ability> accept    # Accept bag ability
b:<ability> decline   # Decline bag ability
pass                  # End turn
```

### Common Graph Queries

```python
# Players
state.get_active_player()
state.get_player_lore("p1")

# Cards
state.get_cards_in_zone("p1", "hand")
state.get_cards_in_play("p1")
state.get_card_state("Beast.27")

# Action edges
state.update_action_edges()
state.has_action_edge("Beast.27", "p1-lore", "can_quest")
```

---

## Next Steps

**New to the project?**
1. Read [README.md](./README.md) for architecture deep dive
2. Run `python server.py` and test API with curl
3. Browse code in `rules_engine/` and `game_state/`
4. Check [cards.impl.md](./cards.impl.md) for contribution opportunities

**Need help?**
- Check [DOCS.md](./DOCS.md) for documentation index
- Search `docs/technical/` for specific topics
- Review [DEPLOY.md](./DEPLOY.md) for environment setup

---

**Last Updated:** 2025-11-03
**Maintained By:** Development Team
**Questions?** See [DOCS.md](./DOCS.md) for full documentation index
