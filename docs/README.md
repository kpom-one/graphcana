# Graphcana API Documentation

## Overview

Graphcana is a graph-native game state engine for Disney Lorcana TCG with ML integration. The API provides endpoints to generate game states, manage saved games, and serve the Lenses UI.

**Core Principle**: Pure functional flow - no phase tracking, no memory between actions. Each API call replays the game log from scratch to produce the current graph state.

## Quick Start

### Starting the Server

```bash
python server.py
```

Server runs on `http://localhost:8008`

### Basic Example

Generate a simple game state:

```bash
curl -X POST http://localhost:8008/generate-graph \
  -H "Content-Type: application/json" \
  -d '{
    "lines": ["s:t1", "i:simba-protective-cub", "pass"],
    "seed": 42,
    "decks": {
      "p1": "blurple",
      "p2": "yellow-steel"
    }
  }'
```

## Core Concepts

### Graph Structure

The game state is represented as a **NetworkX MultiDiGraph**:

- **Nodes** = Game entities (players, cards, zones, abilities, effects)
- **Edges** = Relationships and legal actions

#### Node Types

| Type | Description | Example ID |
|------|-------------|------------|
| `player` | Player state (lore, ink) | `player:p1` |
| `zone` | Card zones | `zone:hand:p1` |
| `character` | Characters in play | `character:Simba.42` |
| `item` | Items in play | `item:Dinglehopper.13` |
| `card_in_zone` | Cards in hidden zones | `card:7:zone:deck:p1` |
| `ability` | Triggered abilities | `ability:fire-the-cannons.5` |
| `static-effect` | Continuous effects | `static-effect:shift.9` |
| `turn` | Turn state | `turn:1` |

#### Edge Types

**Structural Edges** (relationships):
- `owned_by` - Entity belongs to player
- `in_zone` - Card is in zone
- `triggered` - Ability was triggered
- `from_source` - Ability/effect source
- `modifies` - Effect modifies entity

**Action Edges** (legal moves):
- `can_quest` - Character can quest
- `can_challenge` - Character can challenge target
- `can_ink` - Card can be inked
- `can_play` - Card can be played
- `can_sing` - Character can sing song
- `can_target` - Ability can target entity
- `can_accept` - Can accept bag ability
- `can_decline` - Can decline bag ability

### Log DSL (Domain Specific Language)

Game actions are encoded as simple text commands:

| Command | Description | Example |
|---------|-------------|---------|
| `s:t1` | Start turn N | `s:t1` starts turn 1 |
| `i:card-name` | Ink a card | `i:simba-protective-cub` |
| `p:card-name` | Play a card | `p:elsa-snow-queen` |
| `q:card-instance` | Quest with character | `q:Simba.42` |
| `c:attacker defender` | Challenge | `c:Simba.42 Maleficent.8` |
| `s:song:singer` | Sing a song | `s:let-it-go:Elsa.15` |
| `b:ability action` | Bag ability | `b:fire-the-cannons accept` |
| `pass` | End turn | `pass` |

**Card Instances**: When a card is played, it gets a unique instance ID (e.g., `Simba.42`). Use this ID to reference specific cards in play.

## API Endpoints

### Graph Generation

#### `POST /generate-graph`

**Primary API endpoint** - Replays log lines and returns the resulting graph state.

**Request Body**:
```json
{
  "lines": ["s:t1", "i:card-name", "pass"],
  "seed": 42,
  "decks": {
    "p1": "blurple",
    "p2": "yellow-steel"
  }
}
```

**Response** (200 OK):
```json
{
  "nodes": {
    "player:p1": {
      "type": "player",
      "properties": {
        "lore": 0,
        "ink_available": 1
      }
    },
    "character:Simba.42": {
      "type": "character",
      "properties": {
        "name": "Simba - Protective Cub",
        "strength": 3,
        "willpower": 4,
        "cost": 3,
        "lore": 1
      }
    }
  },
  "edges": [
    {
      "from": "character:Simba.42",
      "to": "zone:play:p1",
      "type": "in_zone"
    },
    {
      "from": "character:Simba.42",
      "to": "player:p1",
      "type": "can_quest"
    }
  ],
  "metadata": {
    "active_player": "p1",
    "turn_number": 1,
    "phase": "main"
  }
}
```

**Error Responses**:
- `400` - Missing or invalid fields
- `404` - Deck not found
- `500` - Server error during processing

#### `POST /generate-game-tree`

**Game tree endpoint** - Generates a graph-of-graphs representing all possible game states and action transitions.

This endpoint builds a "game tree" where:
- Each **meta-node** represents a complete explored game state
- Each **meta-edge** represents a possible action transition
- **Explored edges** (with `to` target) show the actual game progression from the log
- **Unexplored edges** (with `to: null`) show alternative actions that could have been taken

**Use Cases**:
- ML training data (state-action pairs with outcomes)
- Game analysis and decision tree visualization
- Strategic planning and "what-if" analysis
- Reinforcement learning environments

**Request Body**:
```json
{
  "lines": ["s:t1", "i:simba-protective-cub", "pass"],
  "seed": 42,
  "decks": {
    "p1": "blurple",
    "p2": "yellow-steel"
  }
}
```

**Response** (200 OK):
```json
{
  "nodes": {
    "state_0": {
      "explored": true,
      "line_index": 0,
      "game_state": {
        "nodes": {...},
        "edges": [...],
        "metadata": {...}
      }
    },
    "state_1": {
      "explored": true,
      "line_index": 1,
      "game_state": {...}
    }
  },
  "edges": [
    {
      "from": "state_0",
      "to": "state_1",
      "log_line": "s:t1",
      "explored": true
    },
    {
      "from": "state_0",
      "to": null,
      "log_line": "i:elsa-snow-queen",
      "explored": false
    }
  ],
  "metadata": {
    "total_states": 4,
    "explored_states": 4,
    "unexplored_branches": 23
  }
}
```

**Error Responses**:
- `400` - Missing or invalid fields
- `404` - Deck not found
- `500` - Server error during processing

### Game Management

#### `GET /games`

List all available saved games.

**Example**:
```bash
curl http://localhost:8008/games
```

**Response**:
```json
{
  "games": ["test.log", "my-game.log", "game2.log"]
}
```

#### `POST /games`

Save or update a game in the database.

**Request Body**:
```json
{
  "gamename": "my-game",
  "lines": ["s:t1", "i:card-name", "pass"],
  "seed": 42,
  "decks": {
    "p1": "blurple",
    "p2": "yellow-steel"
  }
}
```

**Response** (200 OK):
```json
{
  "success": true,
  "gamename": "my-game",
  "game_id": 42
}
```

**Storage**: Games are stored in SQLite database (`data/graphcana.db`) with:
- Newline-delimited log lines
- Seed (integer or hand-spec format)
- Foreign keys to deck records

#### `GET /games/{gamename}`

Load a saved game from the database.

**Example**:
```bash
curl http://localhost:8008/games/my-game
```

**Response** (200 OK):
```json
{
  "gamename": "my-game",
  "lines": ["s:t1", "i:card-name", "pass"],
  "seed": 42,
  "decks": {
    "p1": "blurple",
    "p2": "yellow-steel"
  }
}
```

**Security**: Path traversal is blocked (no `..`, `/`, `\` in gamename).

### Deck Management

#### `GET /decks`

List all available deck files.

**Example**:
```bash
curl http://localhost:8008/decks
```

**Response**:
```json
{
  "decks": ["blurple.dek", "yellow-steel.dek", "amber-steel.dek"]
}
```

#### `GET /decks/{filename}`

Get parsed contents of a specific deck.

**Example**:
```bash
curl http://localhost:8008/decks/blurple.dek
```

**Response**:
```json
{
  "name": "blurple",
  "cards": [
    {"count": 3, "name": "Simba - Protective Cub"},
    {"count": 4, "name": "Elsa - Snow Queen"}
  ],
  "total": 60
}
```

**Deck File Format** (`.dek`):
```
3 Simba - Protective Cub
4 Elsa - Snow Queen
2 Let It Go
# Comments are ignored
```

### Views (Lenses SPA)

The Lenses interface is a Svelte-based single-page application. All routes serve the same SPA which handles client-side routing.

#### `GET /`

**Root** - Redirects to `/lenses` (301 permanent redirect)

#### `GET /lenses` or `GET /lenses/games`

**Games Lens** - Game browser and analysis interface

**Features**:
- List all saved games
- Navigate through log lines
- View game metadata (seed, decks, line count)
- Tabbed interface: Overview, Graph (coming soon), Play (coming soon), Meta (coming soon)
- URL format: `/lenses/games/<gamename>/<tab>`

**URL**: `http://localhost:8008/lenses/games`

#### `GET /lenses/decks`

**Decks Lens** - Deck browser interface

**Features**:
- List all available decks
- View deck contents with card images
- Deck metadata display
- Grid-based card image layout

**URL**: `http://localhost:8008/lenses/decks`

### Assets

#### `GET /card-image/{card_name}`

Proxy for card images - redirects to Lorcana API.

**Example**: `/card-image/simba-protective-cub` → 302 redirect to image URL

#### `GET /lib/{filename}`

Serve JS/CSS library files from `visualizer/lib/` (legacy support)

#### `GET /data/{filename}`

Serve data files (like card backs) from `data/`

## Usage Examples

### Example 1: Replay a Complete Game

```bash
curl -X POST http://localhost:8008/generate-graph \
  -H "Content-Type: application/json" \
  -d '{
    "lines": [
      "s:t1",
      "i:simba-protective-cub",
      "pass",
      "s:t2",
      "i:elsa-snow-queen",
      "pass",
      "s:t3",
      "p:simba-protective-cub",
      "pass"
    ],
    "seed": 42,
    "decks": {
      "p1": "blurple",
      "p2": "yellow-steel"
    }
  }'
```

### Example 2: Save and Load a Game

**Save**:
```bash
curl -X POST http://localhost:8008/games \
  -H "Content-Type: application/json" \
  -d '{
    "gamename": "test-game-1",
    "lines": ["s:t1", "pass"],
    "seed": 123,
    "decks": {"p1": "blurple", "p2": "yellow-steel"}
  }'
```

**Load**:
```bash
curl http://localhost:8008/games/test-game-1
```

### Example 3: List and Get Deck Contents

**List all decks**:
```bash
curl http://localhost:8008/decks
```

**Get specific deck**:
```bash
curl http://localhost:8008/decks/blurple.dek
```

### Example 4: Generate Game Tree (ML/Analysis)

Generate a game tree showing all possible actions at each state:

```bash
curl -X POST http://localhost:8008/generate-game-tree \
  -H "Content-Type: application/json" \
  -d '{
    "lines": ["s:t1", "i:simba-protective-cub", "pass"],
    "seed": 42,
    "decks": {"p1": "blurple", "p2": "yellow-steel"}
  }'
```

This returns a graph-of-graphs with:
- All explored states from the log
- All possible alternative actions at each state
- Complete game state snapshots for each explored node
- Perfect for ML training data or strategic analysis

### Example 5: Generate Empty Initial State

```bash
curl -X POST http://localhost:8008/generate-graph \
  -H "Content-Type: application/json" \
  -d '{
    "lines": [],
    "seed": 42,
    "decks": {"p1": "blurple", "p2": "yellow-steel"}
  }'
```

This returns the initial game state with shuffled decks and no actions taken.

## Graph State Structure

### Complete Example Response

```json
{
  "nodes": {
    "player:p1": {
      "type": "player",
      "properties": {
        "player_id": "p1",
        "lore": 5,
        "ink_available": 3
      }
    },
    "zone:hand:p1": {
      "type": "zone",
      "properties": {
        "zone_type": "hand",
        "owner": "p1"
      }
    },
    "character:Simba.42": {
      "type": "character",
      "properties": {
        "instance_id": "Simba.42",
        "name": "Simba - Protective Cub",
        "cost": 3,
        "strength": 3,
        "willpower": 4,
        "lore": 1,
        "exerted": false,
        "damage": 0
      }
    }
  },
  "edges": [
    {
      "from": "character:Simba.42",
      "to": "zone:play:p1",
      "type": "in_zone"
    },
    {
      "from": "character:Simba.42",
      "to": "player:p1",
      "type": "owned_by"
    },
    {
      "from": "character:Simba.42",
      "to": "player:p1",
      "type": "can_quest",
      "properties": {
        "lore_value": 1
      }
    }
  ],
  "metadata": {
    "active_player": "p1",
    "turn_number": 3,
    "phase": "main"
  }
}
```

## Testing

### Recommended Testing Workflow

1. **Test API endpoint directly** (fastest):
   ```bash
   curl http://localhost:8008/generate-graph -X POST -H "Content-Type: application/json" -d '...'
   ```

2. **Test in Lenses UI** (visual debugging):
   - Open `http://localhost:8008/lenses/games`
   - Select a saved game
   - Navigate through log lines
   - View game state at any point

3. **Test Decks** (deck management):
   - Open `http://localhost:8008/lenses/decks`
   - Browse available decks
   - View deck contents with card images

### Important Testing Notes

- Always use `curl` for API testing - don't create arbitrary test logs
- Game state is nuanced (ink, hand contents, deck order) - refer to existing log files
- Performance: Full 96-action game replay takes ~18-20ms

## Architecture

```
Lenses (Svelte SPA)
    ↓ HTTP API
Flask Server (server.py)
    ↓
Log Parser (replays logs)
    ↓
Rules Engine (game logic)
    ↓
Game State (NetworkX MultiDiGraph)
```

**Key Files**:
- `server/` - Flask app and route modules
- `server/__init__.py` - App factory
- `server/routes/generate_graph.py` - Core graph generation
- `server/routes/save_game.py` - Game persistence
- `server/routes/decks.py` - Deck file serving
- `server/routes/views.py` - SPA and asset serving
- `lenses/` - Svelte-based UI (Games and Decks lenses)
- `log_parser/` - Log DSL parsing
- `rules_engine/` - Game rules (pure functions)
- `game_state/` - Graph mutations

## OpenAPI Specification

Full OpenAPI 3.0 schema available at: [`docs/openapi.yaml`](./openapi.yaml)

You can use tools like Swagger UI or Redoc to render the spec:

```bash
# Using docker + swagger-ui
docker run -p 8080:8080 -e SWAGGER_JSON=/openapi.yaml -v $(pwd)/docs:/docs swaggerapi/swagger-ui

# Then open http://localhost:8080
```

## ML Integration

The graph structure is designed to be ML-ready:

- **GNN-compatible**: Direct export to PyTorch Geometric / DGL
- **Action edges encode legal move space**: Model learns from `can_*` edges
- **State history available**: Replay to any line for training data
- **JSON export suitable** for ML frameworks

## Error Handling

### Common Errors

**400 Bad Request**:
```json
{
  "error": "Missing 'lines' in request body"
}
```
Fix: Ensure all required fields are present and correct types.

**404 Not Found**:
```json
{
  "error": "Game not found: my-game"
}
```
Fix: Check gamename/deck filename exists.

**500 Internal Server Error**:
```json
{
  "error": "Failed to save game: permission denied"
}
```
Fix: Check file permissions, disk space, or game logic bugs.

## Performance

- Full 96-action game replay: ~18-20ms
- State snapshots cached in memory (future optimization)
- Action edge recomputation: O(n²) but acceptable (<50 nodes typical)

## Security

- Path traversal blocked in all file operations
- Only `.dek` files served from deck endpoint
- No arbitrary code execution
- Input validation on all endpoints

## Contributing

When adding new endpoints:

1. Create route module in `server/routes/`
2. Register with app in `server/__init__.py`
3. Update `docs/openapi.yaml` with new endpoint
4. Update this README with examples
5. Test with `curl` before committing

## License

See project root for license information.
