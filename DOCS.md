# Graphcana Documentation Index

**Quick Links:** [Quick Start](#quick-start) | [Architecture](#architecture) | [API Reference](#api-reference) | [Development](#development) | [Deployment](#deployment)

---

## Quick Start

### Running Locally

```bash
# Start server
python server.py

# Access Lenses UI
open http://localhost:8008/lenses/games
```

### Understanding the System

Graphcana is a **graph-native game state engine** for Disney Lorcana. The entire game state is a directed graph where:

- **Nodes** = Players, cards, zones, abilities
- **Edges** = Relationships (ownership, location) and actions (can_quest, can_play)

```
Player ─owns→ Character ─in_zone→ Play Zone
         └─can_quest→ Lore Zone
```

See: **[README.md](./README.md)** for deep architecture dive

---

## Documentation Structure

### Core Documentation

| Document | Purpose | Audience |
|----------|---------|----------|
| **[README.md](./README.md)** | Complete architecture, ML integration, philosophy | Developers, AI/ML engineers |
| **[docs/README.md](./docs/README.md)** | HTTP API reference, endpoints, examples | API consumers, frontend devs |
| **[DEPLOY.md](./DEPLOY.md)** | Docker deployment, production setup | DevOps, deployment |
| **[AGENT_BRIEFING.md](./AGENT_BRIEFING.md)** | AI agent context, codebase map | AI assistants, new devs |
| **[cards.impl.md](./cards.impl.md)** | Card implementation status, priorities | Game logic developers |
| **[lenses/README.md](./lenses/README.md)** | Frontend UI (Svelte), components, development | Frontend developers |

### Technical References

| Document | Topic | Location |
|----------|-------|----------|
| Performance Optimization | Profiling, bottlenecks, future work | See README.md §Performance |
| Graph State Format | JSON schema, node/edge types | See docs/README.md §Graph State |
| Log DSL Syntax | Game action commands | See docs/README.md §Log DSL |

### Development Guides

| Guide | Purpose | Location |
|-------|---------|----------|
| Adding New Cards | Card ability implementation | See README.md §Extending |
| Frontend Development | Lenses UI (Svelte) | `lenses/README.md` |
| Database Schema | SQLite structure, migrations | See DEPLOY.md §Data Persistence |
| Testing Strategy | Unit tests, integration tests | `docs/testing.md` (future) |

---

## Architecture Overview

### Three-Layer Design

```
┌──────────────────────┐
│  log_parser/         │  Orchestrates game flow
│  orchestrator.py     │  parse_action("q:Beast", state, "p1")
└──────┬───────────────┘
       │
       ├─────────────┬─────────────┐
       ▼             ▼             ▼
┌─────────────┐  ┌──────────┐  ┌──────────┐
│ game_state  │  │  rules   │  │constants │
│             │  │  engine  │  │         │
│ GraphGame   │  │          │  │ Zone,   │
│ State       │  │          │  │ EdgeType│
└─────────────┘  └──────────┘  └──────────┘
```

**Key Principles:**

1. **Graph is the API** - Universal exchange format
2. **Log parser is replaceable** - Just one way to populate state
3. **Rules engine is independent** - Pure functions, standalone
4. **ML-first design** - GNN-ready, action edges = policy space

See: **[README.md](./README.md)** for complete details

---

## API Reference

### Primary Endpoints

```bash
# Generate graph from log lines
POST /generate-graph
{
  "lines": ["s:t1", "i:simba-protective-cub", "pass"],
  "seed": 42,
  "decks": {"p1": "blurple", "p2": "yellow-steel"}
}

# Get saved game
GET /games/{gamename}

# List available decks
GET /decks
```

### Graph Response Format

```json
{
  "nodes": {
    "p1": {"type": "player", "lore": 5, "ink_available": 3},
    "Beast.27": {"type": "character", "exerted": false, "damage": 0}
  },
  "edges": [
    {"from": "Beast.27", "to": "p1", "type": "owned_by"},
    {"from": "Beast.27", "to": "p1-lore", "type": "can_quest"}
  ]
}
```

See: **[docs/README.md](./docs/README.md)** for full API specification

---

## Package Structure

```
graphcana/
├── rules_engine/       # Pure game logic (can_quest, execute_play)
├── game_state/         # Graph operations (GraphGameState)
├── log_parser/         # Log → state population
├── lenses/             # Svelte UI (Games, Decks lenses)
├── server/             # Flask API
│   └── routes/         # Modular route handlers
├── data/               # Game logs, decks, SQLite DB
└── docs/               # Documentation
```

**Dependency Flow:** `log_parser` → `game_state` → `rules_engine` → `constants`

See: **[README.md § Package Structure](./README.md#package-structure)** for details

---

## Development

### Local Setup

```bash
# Backend
python -m venv .venv
.venv/bin/pip install -r requirements.txt

# Frontend
cd lenses
npm install
npm run build

# Run server
python server.py
```

### Making Changes

**Adding a new card:**
1. Define ability in `rules_engine/abilities/card_configs.py`
2. Implement effect handler in `rules_engine/abilities/common.py`
3. Update log parser if new syntax needed
4. Test with curl or UI

**Adding an API endpoint:**
1. Create route in `server/routes/`
2. Register in `server/__init__.py`
3. Update `docs/README.md`
4. Test with curl

**Frontend changes:**
1. Edit Svelte components in `lenses/src/`
2. Rebuild: `cd lenses && npm run build`
3. Refresh browser (Flask serves `lenses/dist/`)

See: **[README.md § Extending](./README.md#extending-the-system)** for details

---

## Deployment

### Docker (Recommended)

```bash
# Create user accounts
htpasswd -c .htpasswd username

# Start services
docker-compose up -d

# Access
open http://localhost
```

### Manual Deployment

```bash
# Install dependencies
just setup

# Build frontend
just build

# Run server
just run
```

See: **[DEPLOY.md](./DEPLOY.md)** for complete deployment guide

---

## Troubleshooting

### Common Issues

| Issue | Solution | Reference |
|-------|----------|-----------|
| Images look blurry in UI | Fixed - high-quality rendering enabled | See lenses/README.md §Troubleshooting |
| Port 8008 in use | Change port in docker-compose.yml | DEPLOY.md §Troubleshooting |
| Database errors | Check stats: `just db-stats` | DEPLOY.md §Database Issues |
| Card not working | Check implementation status | cards.impl.md |

### Getting Help

1. Check **[AGENT_BRIEFING.md](./AGENT_BRIEFING.md)** for AI agent context
2. Search issues on GitHub (if applicable)
3. Review relevant doc section above
4. Ask in team chat/forum

---

## Technical Deep Dives

### Image Quality in Lenses UI

The Svelte frontend initially rendered card images with pixelation due to:
1. Global CSS forcing `image-rendering: pixelated` (for pixel art)
2. vis.js graph library using `interpolation: false`

**Solution:** Removed CSS overrides, enabled browser default high-quality downscaling (fixed 2025-11-03)

See: **[lenses/README.md](./lenses/README.md)** for UI-specific troubleshooting

### Performance Considerations

- Full 96-action game replay: **18-20ms**
- Action edge computation: O(n²) but acceptable (n < 50 typical)
- Optimization deferred until profiling shows bottlenecks

See: **[README.md § Performance](./README.md#performance-considerations)** for optimization opportunities

### ML Integration Patterns

The graph structure enables:
- **GNN training** - Direct export to PyTorch Geometric
- **RL action space** - Action edges = legal moves
- **Imitation learning** - Log replays = expert demonstrations
- **MCTS** - State forking via deepcopy

See: **[README.md § ML & AI](./README.md#ml--ai-integration)** for examples

---

## Contributing

### Documentation Standards

When adding/updating docs:

1. **Update this index** if adding new docs
2. **Link liberally** - docs should reference each other
3. **Example-driven** - show curl commands, code snippets
4. **Audience-aware** - mark technical depth (beginner/advanced)
5. **Keep it DRY** - one source of truth, others link to it

### Code Documentation

- **README.md** - Architecture, philosophy, ML integration (comprehensive)
- **docs/README.md** - API contracts, usage examples (practical)
- **Inline comments** - Why, not what (code explains what)
- **Docstrings** - Public API functions only

---

## Quick Reference

### Essential Commands

```bash
# Development
python server.py              # Start Flask server
curl http://localhost:8008/games  # Test API

# Frontend
cd lenses && npm run build    # Build Svelte UI
cd lenses && npm run dev      # Watch mode (future)

# Database
just db-stats                 # Show DB info
just db-backup                # Backup database

# Docker
docker-compose up -d          # Start services
docker-compose logs -f        # View logs
```

### Key Files

```
server.py                     # Flask entry point
rules_engine/abilities/card_configs.py  # Card abilities
game_state/graph_state.py    # Graph operations
log_parser/orchestrator.py   # Log replay
lenses/src/App.svelte         # UI root
```

### Important Concepts

- **Instance ID** - Unique card identifier (e.g., `Beast.27`)
- **Action edges** - Graph edges representing legal moves
- **Log DSL** - Text format for game actions (`i:`, `p:`, `q:`, etc.)
- **Graph state** - NetworkX MultiDiGraph representing game
- **Lenses** - Svelte-based UI views (Games, Decks)

---

## Document Maintenance

**Last major update:** 2025-11-03
**Maintained by:** Development team
**Review frequency:** Update when adding features/docs

**Outdated docs?** Open an issue or PR to fix them.
