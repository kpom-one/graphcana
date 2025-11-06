# Graphcana Architecture

**A graph-native game state engine for Disney Lorcana with ML-first design principles.**

---

## Table of Contents

1. [Overview](#overview)
2. [Core Philosophy](#core-philosophy)
3. [Package Structure](#package-structure)
4. [Use Cases](#use-cases)
5. [Data Flow](#data-flow)
6. [Deep Dive: Packages](#deep-dive-packages)
7. [ML & AI Integration](#ml--ai-integration)
8. [Extending the System](#extending-the-system)
9. [API Contracts](#api-contracts)
10. [Future Roadmap](#future-roadmap)

---

## Overview

Graphcana is a **graph-native game state engine** for Disney Lorcana TCG. Unlike traditional game engines that use nested dictionaries or OOP hierarchies, Graphcana represents the entire game state as a directed graph using NetworkX.

### Why Graph-Native?

**Game state IS a graph:**
- Players, cards, zones, abilities = **nodes**
- Ownership, location, legal actions = **edges**
- Card properties (damage, cost, exerted) = **node attributes**

**This enables:**
- Direct integration with Graph Neural Networks (GNNs)
- Natural representation of complex game interactions
- Query-based game state inspection
- Action space encoded as graph edges

---

## Core Philosophy

### 1. **Separation of Concerns**

Three independent layers that can be mixed and matched:

```
┌──────────────────────┐
│  log_parser/         │  Orchestrates game flow, creates & queries state
│  orchestrator.py     │  parse_action("q:Beast", state, "p1")
└──────┬───────────────┘
       │
       ├─────────────┬─────────────┐
       ▼             ▼             ▼
┌─────────────┐  ┌──────────┐  ┌─────────────────┐
│ game_state  │  │  rules   │  │  constants      │
│             │  │  engine  │  │  (Zone, etc)    │
│ GraphGame   │  │          │  │                 │
│ State       │  │          │  │                 │
└─────────────┘  └─────┬────┘  └─────────────────┘
                       │
                       │ execute_quest(state, ...)
                       │ execute_play(state, ...)
                       ▼
                 ┌─────────────┐
                 │ game_state  │
                 │ (mutates)   │
                 └─────────────┘
```

- **rules_engine**: Pure functions for game rules (can_quest, execute_play) - mutates state passed to it
- **game_state**: Graph operations and queries (no log knowledge) - the stateful container
- **log_parser**: Log format → function calls - creates state instances, queries state, calls rules_engine

### 2. **Graph as API Surface**

The game state graph is the **universal exchange format**:

```python
# Export to JSON
state_dict = state.to_dict()
# {
#   "nodes": {"p1": {"type": "player", "lore": 5, ...}, ...},
#   "edges": [{"from": "Beast.27", "to": "p1", "type": "owned_by"}, ...]
# }
```

**This means:**
- Log parser can be replaced with ANY system that produces this format
- Live game UI, AI agents, replay tools all speak the same language
- No coupling to specific log syntax

### 3. **ML-First Design**

Every design decision considers ML/AI use cases:
- Graph structure → GNN input
- Action edges → policy network action space
- State snapshots → training data
- Instance IDs → temporal tracking

---

## Package Structure

```
graphcana/
│
├── rules_engine/              # Pure game logic
│   ├── conditions/            # Legal action checks (can_quest, can_play)
│   ├── effects/               # Action execution (execute_quest, execute_ink)
│   ├── abilities/             # Card-specific abilities
│   ├── queries/               # Game state queries (get_opponent)
│   ├── card_lookup.py         # Card database access
│   └── game_init.yaml         # Initial game state configuration
│
├── game_state/                # Graph state management
│   ├── __init__.py
│   └── graph_state.py         # GraphGameState class
│
├── log_parser/                # Log format interpreter
│   ├── __init__.py
│   └── orchestrator.py        # Game flow orchestration
│
├── lenses/                    # Svelte-based UI
│   ├── src/
│   │   ├── App.svelte        # Root component with routing
│   │   ├── lib/api.js        # Backend API client
│   │   └── lenses/           # View components
│   │       ├── Games.svelte  # Games browser/analysis
│   │       └── Decks.svelte  # Decks browser
│   └── dist/                 # Built production files
│
├── server.py                  # Flask API server
├── constants.py               # Shared enums (Zone, EdgeType, NodeType)
└── data/                      # Game logs and card data
```

### Dependency Graph

```
                    ┌──────────────┐
                    │  constants   │
                    └──────┬───────┘
                           │
        ┌──────────────────┼──────────────────┐
        │                  │                  │
        ▼                  ▼                  ▼
┌───────────────┐  ┌──────────────┐  ┌──────────────┐
│ rules_engine  │  │  game_state  │  │  log_parser  │
│               │  │  (depends on │  │  (depends on │
│               │  │  rules_engine│  │  both)       │
└───────────────┘  │  for action  │  └───────┬──────┘
                   │  edges)      │          │
                   └──────────────┘          │
                           │                 │
                           └─────────────────┘
                                     │
                                     ▼
                              ┌──────────────┐
                              │   server.py  │
                              └──────────────┘
```

**Key insights:**
- `rules_engine`: Independent, pure game logic (can be used standalone)
- `game_state`: Depends on `rules_engine` for action edge computation (can_quest, can_play, etc.)
- `log_parser`: Depends on BOTH - creates `GraphGameState` instances AND calls `rules_engine` functions
- `server.py`: Just HTTP wrapper around `log_parser` + serves static files

---

## Use Cases

### 1. **Game Log Replay & Visualization** (Current)

Parse human-written game logs and visualize state at any point:

```bash
python server.py
# Open http://localhost:8008/games
# Browse saved games and step through line-by-line
```

**Log format example:**
```

s:t10
p:diablo-obedient-raven     # play the bird
i:genie-satisfied-dragon    # ink the genie
p:doc-bold-knight           # play the doc
b:drastic-measures decline  # decline the bag ablity
p:calhoun-marine-sergeant   # play calhoun
s:strength-of-a-raging-fire:genie-wish-fulfilled.36 target:genie-wish-fulfilled.18
# sing strength with the genie played on line 36 and targetting the one played on line 18
```

### 2. **Live Game State Tracking** (Future)

Replace log parser with live game input:

```python
from game_state import GraphGameState
from rules_engine.effects import execute_play

state = GraphGameState()
state.initialize_from_config(game_init)

# Player clicks "Play Beast"
execute_play(state, "p1", "Beast", instance_id="Beast.1", params={})

# Export state to UI
ui_data = state.to_dict()
```

### 3. **AI Training Data Generation** (Future)

Replay thousands of games, export state-action pairs:

```python
from log_parser import replay_log, load_game_init

game_init = load_game_init()
logs = load_all_game_logs()

training_data = []
for log_lines in logs:
    for line_idx, line in enumerate(log_lines):
        state_before = get_state_at_line(line_idx)
        action = parse_action_string(line)
        state_after = get_state_at_line(line_idx + 1)

        training_data.append({
            "state": state_before.to_dict(),
            "action": action,
            "next_state": state_after.to_dict()
        })

save_training_data(training_data)
```

### 4. **Game Tree Search / MCTS** (Future)

Fork states to explore alternative actions:

```python
import copy

def get_legal_actions(state):
    """Action edges = legal moves."""
    actions = []
    for u, v, data in state.G.edges(data=True):
        if data.get('type') in ['can_quest', 'can_play', ...]:
            actions.append(data['action_line'])
    return actions

def simulate_action(state, action):
    """Fork state and apply action."""
    new_state = copy.deepcopy(state)
    parse_action(action, new_state, new_state.get_active_player())
    return new_state

# MCTS simulation
for action in get_legal_actions(state):
    child_state = simulate_action(state, action)
    value = evaluate(child_state)
    update_mcts_tree(action, value)
```

### 5. **Rule Validation & Testing** (Current + Future)

Test game rules against known-correct logs:

```python
# Regression test: replaying a log should never fail
def test_replay_log():
    state, errors = replay_log(load_test_log())
    assert errors == "", f"Replay failed: {errors}"

# Unit test: specific rule behavior
def test_quest_gives_lore():
    state = create_test_state()
    execute_quest(state, "p1", "Beast.1")
    assert state.get_player_lore("p1") == 2  # Beast has 2 lore
```

---

## Data Flow

### Log Replay Flow

```
┌──────────────┐
│  log.txt     │  "q:Beast"
└──────┬───────┘
       │
       ▼
┌──────────────────────┐
│  log_parser/         │
│  orchestrator.py     │  parse_action("q:Beast", state, "p1")
└──────┬───────────────┘
       │
       ├─────────────────────────┐
       ▼                         ▼
┌──────────────┐        ┌─────────────────┐
│ rules_engine │        │   game_state    │
│ execute_quest│───────►│  GraphGameState │
└──────────────┘        └────────┬────────┘
                                 │ state.to_dict()
                                 ▼
                        ┌─────────────────┐
                        │   server.py     │
                        │   /generate-graph│
                        └────────┬────────┘
                                 │ JSON
                                 ▼
                        ┌─────────────────┐
                        │  Lenses SPA     │
                        │  (Svelte)       │
                        └─────────────────┘
```

### Action Edge Computation Flow

```
Player action
    ↓
state.exert_card("Beast.27")  ← game_state mutation
    ↓
state.update_action_edges()   ← recompute legal moves
    ↓
for each card in play:
    if rules_engine.can_quest(state, card):  ← rules check
        state.G.add_edge(card, "turn", type="can_quest")  ← add action edge
    ↓
Action edges now in graph → visible to frontend
```

**Key insight:** Action edges are **derived state**, recomputed from base state + rules.

---

## Deep Dive: Packages

### `rules_engine/` - Pure Game Logic

**Purpose:** Encapsulate all Lorcana game rules as pure functions.

**No knowledge of:**
- Log format
- Graph implementation details
- HTTP APIs

**Structure:**
```
rules_engine/
├── conditions/        # Boolean checks
│   ├── ink.py        # can_ink_card(state, player) -> bool
│   ├── play.py       # can_play_card(state, player, card) -> bool
│   ├── quest.py      # can_quest(state, player, instance_id) -> bool
│   └── challenge.py  # can_challenge(state, player, attacker, defender) -> bool
│
├── effects/          # State mutations
│   ├── ink.py        # execute_ink(state, player, card) -> bool
│   ├── play.py       # execute_play(state, player, card, instance_id, params) -> bool
│   ├── quest.py      # execute_quest(state, player, instance_id) -> bool
│   └── challenge.py  # execute_challenge(state, player, attacker, defender) -> bool
│
├── abilities/        # Card-specific logic
│   ├── card_configs.py   # CARD_ABILITIES = {"Beast": {...}, ...}
│   └── common.py     # Shared ability helpers
│
├── queries/          # Game state queries
│   └── state.py      # get_opponent(player), is_card_in_play(state, card), ...
│
└── card_lookup.py    # Card database queries
    # get_card_lore(card_name), get_card_cost(card_name), ...
```

**Philosophy:**
- `conditions/` = "Can I do this?" (read-only)
- `effects/` = "Do this" (mutates state)
- All functions take `state` as first arg
- Return success/failure booleans

**Example:**
```python
# conditions/quest.py
def can_quest(state, player_id, instance_id):
    """Check if character can quest."""
    card_state = state.get_card_state(instance_id)
    if not card_state:
        return False
    if card_state.get("exerted"):
        return False
    current_turn = state.get_turn()
    entered_turn = card_state.get("entered_turn", 0)
    if current_turn <= entered_turn:  # Summoning sickness
        return False
    return True

# effects/quest.py
def execute_quest(state, player_id, instance_id):
    """Execute questing with a character."""
    if not can_quest(state, player_id, instance_id):
        return False

    card_name = state.get_card_state(instance_id)["card_name"]
    lore_value = get_card_lore(card_name)

    state.exert_card(instance_id)
    state.add_lore(player_id, lore_value)
    state.update_action_edges()

    return True
```

**Why this is great:**
- Rules engine can be extracted as separate package
- Easy to unit test: `assert can_quest(test_state, "p1", "Beast.1") == True`
- No coupling to log format or graph internals

---

### `game_state/` - Graph State Management

**Purpose:** Manage the game state as a NetworkX directed graph.

**File:** `game_state/graph_state.py`

**Class:** `GraphGameState`

**Philosophy:**
- Graph is the single source of truth
- All queries and mutations go through class methods
- No direct graph manipulation outside this class
- Two types of edges:
  - **Structural edges**: Permanent relationships (owned_by, in_zone)
  - **Action edges**: Computed legal moves (can_quest, can_play)

**Node Types:**
```python
- "turn"        # Game turn state (number, active_player, phase)
- "player"      # Player entities (lore, ink, drops)
- "zone"        # Card zones (deck, hand, discard, inkwell, play, lore)
- "character"   # Character cards in play
- "item"        # Item cards in play
- "card_in_zone" # Cards in hidden zones (deck/hand/discard/inkwell)
- "ability"     # Triggered abilities in the bag
```

**Edge Types:**
```python
# Structural (permanent)
- "owned_by"      # Card/zone → player
- "in_zone"       # Card → zone
- "triggered"     # Ability → player
- "from_source"   # Ability → source card

# Action (computed)
- "can_quest"     # Character → lore zone
- "can_challenge" # Character → opponent character
- "can_ink"       # Hand card → inkwell zone
- "can_play"      # Hand card → play zone
- "can_sing"      # Singer → song card
```

**Key Methods:**

**Queries (read-only):**
```python
state.get_active_player() -> str
state.get_cards_in_zone(player, zone) -> List[str]
state.get_cards_in_play(player) -> List[str]
state.get_card_state(instance_id) -> dict
state.get_bag_triggers() -> List[dict]
```

**Mutations:**
```python
state.exert_card(instance_id)
state.add_lore(player, amount)
state.spend_ink(player, amount) -> bool
state.move_card_between_zones(card, from_zone, to_zone)
state.play_card_to_board(instance_id, card_name, player, ...)
```

**Action Edge Management:**
```python
state.update_action_edges()  # Recompute all legal actions
state.clear_action_edges()   # Remove all action edges
state.has_action_edge(from, to, type) -> bool
```

**Serialization:**
```python
state.to_dict() -> dict  # Export to JSON-serializable format
# {
#   "nodes": {
#     "p1": {"type": "player", "lore": 5, "ink_available": 3, ...},
#     "Beast.27": {"type": "character", "damage": 0, "exerted": False, ...}
#   },
#   "edges": [
#     {"from": "Beast.27", "to": "p1", "type": "owned_by"},
#     {"from": "Beast.27", "to": "p1-lore", "type": "can_quest", "action_line": "q:Beast.27"}
#   ],
#   "metadata": {"turn": 3, "active_player": "p1", ...}
# }
```

**Why this is great for ML:**
- Graph can be directly fed to GNN libraries (PyTorch Geometric, DGL)
- Node features = card properties (damage, cost, lore, exerted)
- Edge features = relationship types encoded as integers
- Action edges = action mask for RL policies
- to_dict() = training data serialization format

---

### `log_parser/` - Log Format Interpreter

**Purpose:** Parse human-readable game logs and replay them into game state.

**Files:**
- `log_parser/orchestrator.py` - Game flow orchestration
- `log_parser/parsers.py` - Individual action parsers

**Philosophy:**
- Understands log syntax (i:, p:, q:, etc.)
- **Creates GraphGameState instances** and queries state
- Calls rules_engine functions to execute actions
- Orchestrates game flow (turn start, pass, bag resolution)
- Manipulates graph through state methods (not directly)

**Log Format (DSL):**
```
s:t<N>                          # Start turn N
i:<card-name>                   # Ink card
p:<card-name> [param:value]     # Play card (with optional params)
q:<card-name>                   # Quest with card
c:<attacker> <defender>         # Challenge
s:<song>:<singer> [param:value] # Sing song with singer
b:<ability> [param:value]       # Resolve bag ability
b:<ability> decline             # Decline optional ability
pass                            # End turn
```

**Key Functions:**

```python
# Initialization
load_game_init() -> dict
# Load rules_engine/game_init.yaml config

initialize_game_state(game_init, reconstructed_decks=None) -> GraphGameState
# Create initial state from config

# Game flow
start_turn(state, turn_num) -> state
# Handle turn start: ready cards, refill ink/drops, draw card

parse_action(action_str, state, active_player, line_number=None) -> bool
# Parse single log line and execute corresponding rules_engine function

# Serialization
format_state_for_output(state) -> dict
# Wrapper around state.to_dict()

# Deck reconstruction
reconstruct_decks_from_log_with_turns(log_lines, game_init) -> dict
# Pre-scan log to infer initial deck order
# Returns: {"p1": ["Beast", "Stitch", ...], "p2": [...]}
```

**Action Parsing Flow:**
```python
def parse_action(action_str, state, active_player, line_number):
    if action_str.startswith("i:"):
        card_name = action_str[2:]
        success = execute_ink(state, active_player, card_name)
        if not success:
            log_error(...)

    elif action_str.startswith("p:"):
        parts = action_str[2:].split()
        card_name = parts[0]
        params = parse_params(parts[1:])
        success = execute_play(state, active_player, card_name, line_number, params)

    elif action_str.startswith("q:"):
        card_name = action_str[2:]
        instance_id = state.find_card_by_name(card_name, active_player)
        success = execute_quest(state, active_player, instance_id)

    # ... more actions
```

**Dependencies:**

The log_parser depends on both `game_state` and `rules_engine`:
```python
from game_state import GraphGameState  # Create state instances
from rules_engine.effects import execute_quest, execute_play  # Mutate state
from rules_engine.queries import get_opponent  # Query game rules

# Usage:
state = GraphGameState()  # Create state
state.initialize_from_config(game_init)  # Initialize
execute_quest(state, player, instance_id)  # Rules engine mutates it
```

**Why log parser is replaceable:**

The log parser is just **one way** to populate game state. You could replace it with:

1. **Live game input:**
```python
# Instead of parse_action("q:Beast", state, player)
# UI directly calls:
execute_quest(state, player, "Beast.27")
```

2. **JSON game log:**
```json
{
  "turn": 1,
  "actions": [
    {"type": "ink", "card": "Stitch"},
    {"type": "play", "card": "Beast", "params": {}},
    {"type": "quest", "instance": "Beast.27"}
  ]
}
```

3. **AI agent:**
```python
# Agent outputs action index
action_idx = policy_network(state_embedding)
action = available_actions[action_idx]
execute_action(state, action)
```

**The game state graph is the universal interface.**

---

## ML & AI Integration

### Why Graph-Native is Perfect for ML

#### 1. **Graph Neural Networks (GNNs)**

The game state IS a graph, so no conversion needed:

```python
import torch
from torch_geometric.data import Data

def state_to_pyg_data(state):
    """Convert GraphGameState to PyTorch Geometric Data object."""

    # Node features: encode card properties
    node_features = []
    node_mapping = {}
    for i, (node_id, node_data) in enumerate(state.G.nodes(data=True)):
        node_mapping[node_id] = i

        # Example feature vector
        features = [
            node_data.get("lore", 0),
            node_data.get("damage", 0),
            node_data.get("cost", 0),
            1 if node_data.get("exerted") else 0,
            encode_type(node_data.get("type")),
        ]
        node_features.append(features)

    # Edge index: COO format
    edge_index = []
    edge_features = []
    for from_id, to_id, edge_data in state.G.edges(data=True):
        from_idx = node_mapping[from_id]
        to_idx = node_mapping[to_id]
        edge_index.append([from_idx, to_idx])

        # Edge features: encode relationship type
        edge_type = encode_edge_type(edge_data.get("type"))
        edge_features.append([edge_type])

    return Data(
        x=torch.tensor(node_features, dtype=torch.float),
        edge_index=torch.tensor(edge_index, dtype=torch.long).t(),
        edge_attr=torch.tensor(edge_features, dtype=torch.float)
    )

# Use in GNN
data = state_to_pyg_data(state)
output = gnn_model(data.x, data.edge_index, data.edge_attr)
```

#### 2. **Reinforcement Learning (RL)**

Action edges encode the legal action space:

```python
def get_action_mask(state):
    """Get legal actions as boolean mask."""
    all_possible_actions = enumerate_all_actions()
    legal_actions = get_legal_actions_from_action_edges(state)

    mask = [action in legal_actions for action in all_possible_actions]
    return torch.tensor(mask, dtype=torch.bool)

# Use in policy network
state_embedding = encode_state(state)
action_logits = policy_network(state_embedding)
action_mask = get_action_mask(state)

# Mask illegal actions
action_logits[~action_mask] = -float('inf')
action_probs = torch.softmax(action_logits, dim=-1)
action = torch.multinomial(action_probs, 1)
```

#### 3. **Imitation Learning**

Replay logs = expert demonstrations:

```python
# Generate training dataset from logs
training_data = []

for log_file in log_files:
    log_lines = load_log(log_file)

    for line_idx, line in enumerate(log_lines):
        state_before = get_state_at_line(line_idx)
        action = parse_action_to_index(line)

        training_data.append({
            "state": state_to_features(state_before),
            "action": action
        })

# Train policy network via supervised learning
for batch in training_data:
    states, actions = batch
    predicted_actions = policy_network(states)
    loss = cross_entropy(predicted_actions, actions)
    loss.backward()
```

#### 4. **Value Function Training**

Use final game outcome as labels:

```python
# Replay game, annotate each state with eventual outcome
game_states = []
for line_idx in range(len(log_lines)):
    state = get_state_at_line(line_idx)
    game_states.append(state)

# Check who won
final_state = game_states[-1]
winner = get_winner(final_state)

# Create training pairs
for state in game_states:
    active_player = state.get_active_player()
    reward = 1 if winner == active_player else -1

    state_embedding = state_to_features(state)
    value_targets.append((state_embedding, reward))

# Train value network
value_network.fit(state_embeddings, rewards)
```

#### 5. **Monte Carlo Tree Search (MCTS)**

Fork states to explore game tree:

```python
import copy

class MCTSNode:
    def __init__(self, state, parent=None):
        self.state = state
        self.parent = parent
        self.children = []
        self.visits = 0
        self.value = 0

    def expand(self):
        """Generate child nodes for each legal action."""
        actions = get_legal_actions(self.state)

        for action in actions:
            # Fork state
            child_state = copy.deepcopy(self.state)
            execute_action(child_state, action)

            child_node = MCTSNode(child_state, parent=self)
            self.children.append(child_node)

    def simulate(self):
        """Rollout game to terminal state."""
        sim_state = copy.deepcopy(self.state)

        while not is_terminal(sim_state):
            actions = get_legal_actions(sim_state)
            action = random.choice(actions)
            execute_action(sim_state, action)

        return get_winner(sim_state)

# Run MCTS
root = MCTSNode(current_state)
for _ in range(num_simulations):
    node = select_node(root)  # UCB selection
    node.expand()
    winner = node.simulate()
    backpropagate(node, winner)

best_action = select_best_child(root)
```

---

## Extending the System

### Adding New Card Abilities

**1. Define ability in rules_engine:**

```python
# rules_engine/abilities/card_configs.py
CARD_ABILITIES = {
    "Beast - Hardheaded": {
        "trigger": "on_play",
        "effect": "deal_damage",
        "params": {
            "damage": 2,
            "target": "chosen_character"
        },
        "optional": False
    }
}
```

**2. Implement effect handler:**

```python
# rules_engine/abilities/common.py
def effect_deal_damage(state, player_id, params):
    """Deal damage to target character."""
    target = params.get("target")
    damage = params.get("damage", 0)

    if target:
        state.damage_card(target, damage)

        # Check if target dies
        target_state = state.get_card_state(target)
        if target_state["damage"] >= get_card_willpower(target_state["card_name"]):
            state.remove_card_from_play(target)

    return True
```

**3. Update log parser (if adding new action syntax):**

```python
# log_parser/orchestrator.py

# If ability uses existing p: syntax with params:
# p:Beast target:Maleficent.15
# No changes needed! Parameters already parsed.

# If ability needs NEW syntax:
elif action_str.startswith("x:"):  # New action type
    # Parse and execute
    ...
```

### Adding New Node/Edge Types

**1. Update constants:**

```python
# constants.py
class NodeType:
    PLAYER = "player"
    ZONE = "zone"
    CHARACTER = "character"
    ITEM = "item"
    LOCATION = "location"  # NEW!

class EdgeType:
    OWNED_BY = "owned_by"
    IN_ZONE = "in_zone"
    AT_LOCATION = "at_location"  # NEW!
```

**2. Update game state:**

```python
# game_state/graph_state.py

def play_location_to_board(self, instance_id, card_name, player_id, ...):
    """Add a location card to play."""
    self.G.add_node(instance_id,
        type=NodeType.LOCATION,
        card_name=card_name,
        owner=player_id,
        ...
    )

    self.G.add_edge(instance_id, player_id, type=EdgeType.OWNED_BY)
    self.G.add_edge(instance_id, Zone.PLAY, type=EdgeType.IN_ZONE)
```

**3. Update visualization (future):**

Graph visualization in the Lenses SPA is coming soon. When implemented, styling for new node types will be handled in the appropriate Svelte components.

### Switching from Log Parser to Live Input

**Current flow:**
```
Log file → log_parser.parse_action() → rules_engine → game_state
```

**New flow:**
```
UI click → execute_* function directly → game_state
```

**Example:**

```python
from game_state import GraphGameState
from rules_engine.effects import execute_quest

# Initialize game
state = GraphGameState()
state.initialize_from_config(load_game_init())

# Player clicks "Quest with Beast"
def on_quest_button_click(card_instance_id):
    player = state.get_active_player()
    success = execute_quest(state, player, card_instance_id)

    if success:
        # Send updated state to UI
        ui_data = state.to_dict()
        send_to_frontend(ui_data)
    else:
        show_error("Cannot quest with this card")
```

**Key insight:** No log parser needed! Just call rules_engine functions directly.

---

## Performance Considerations

### Current Performance Baseline

**Measured on 2025-10-23:**
- Full 96-action game replay: **18-20ms**
- Typical game state: 10-20 cards in play, 5-7 cards in hand
- Action edge computation: Called after every mutation

This is **more than acceptable** for:
- Interactive game replay
- Web visualization
- Single-game analysis
- Development and debugging

### Known Optimization Opportunities

#### 1. Action Edge Computation (O(n²) Full Recomputation)

**Location:** `game_state/graph_state.py:update_action_edges()`

**Current approach:**
```python
def update_action_edges(self):
    """Called after EVERY mutation."""
    self.clear_action_edges()  # Remove all action edges

    # Then iterate through ALL cards to check ALL possible actions
    for card in hand:
        for possible_target in all_nodes:
            if can_do_action(card, target):
                add_edge(card, target)
```

**Why it's O(n²):**
- Iterates all hand cards (n) × all possible targets (m)
- Typical: 7 hand cards × 30 nodes = 210 checks
- Called after ink, play, quest, challenge, damage, etc.

**Why we haven't optimized yet:**
- Current performance is acceptable (18ms for full game)
- Code is simple, correct, and easy to test
- Premature optimization adds complexity and bugs
- This refactored version (as of 2025-10-23) uses helper methods for clarity

**When to optimize:**
- Running 1000s of game simulations for MCTS
- Real-time play requires <1ms response
- Profiling shows this is the bottleneck (profile first!)

**How to optimize (future):**
1. **Incremental updates** - only recompute affected edges
   - Playing a card: Only update that player's hand edges + new character's edges
   - Exerting: Only update that character's quest/challenge edges
   - Damage: Only update damaged character's edges
2. **Dirty flags** - track what changed in last mutation
3. **Lazy evaluation** - compute action edges on-demand, not proactively
4. **Caching** - memoize expensive rule checks (can_play, can_challenge)

**Example incremental approach:**
```python
def play_card_to_board(self, instance_id, card_name, player, ...):
    # ... add card to graph ...

    # Instead of full recomputation:
    # self.update_action_edges()

    # Only update affected edges:
    self._remove_can_play_edge(card_name, player)  # No longer in hand
    self._add_quest_edges_for(instance_id)  # New character can quest
    self._update_challenge_edges_for_player(player)  # New attacker
```

**Estimated improvement:** 10-50x faster for incremental updates (but adds complexity)

#### 2. Card Lookup by Name (Partially Optimized)

**Status:** ✅ **Optimized as of 2025-10-23**

Added `_cards_in_play_index` for O(1) lookups when owner is specified:
```python
# Before: O(n) iteration through all cards
# After: O(1) dictionary lookup
instance_id = state.find_card_by_name("Beast", owner="p1")
```

Still O(n) when owner is not specified (rare case).

#### 3. Card-in-Zone Node Lookup

**Location:** `game_state/graph_state.py:_find_card_in_zone_node()`

**Current:** O(n) iteration through all nodes to find hand card nodes

**Future optimization:** Add zone indexes
```python
# Index: {(player, zone, card_name): node_id}
self._zone_card_index = {}
```

This would make hand card lookups O(1) instead of O(n).

### When to Optimize

**Don't optimize until:**
1. You have profiling data showing the bottleneck
2. Current performance is actually a problem for your use case
3. You have tests in place to prevent regression

**Good reasons to optimize:**
- Running MCTS with 10,000 simulations per move (needs 1000x speedup)
- Training RL agent on millions of games
- Real-time multiplayer needs <10ms response times

**Bad reasons to optimize:**
- "It feels slow" (measure it!)
- "O(n²) is bad" (n=30 is fine!)
- "Someone on the internet said..." (profile YOUR code)

**Optimization priorities:**
1. Profile first - find the actual bottleneck
2. Algorithm improvements (O(n²) → O(n))
3. Data structure improvements (list → dict)
4. Caching/memoization
5. Code-level micro-optimizations (last resort)

### Profiling Tools

```bash
# Time a full game replay
time curl -s 'http://localhost:8008/state?line=96'

# Python profiling
python -m cProfile -s cumtime log_parser/orchestrator.py

# Line-by-line profiling
pip install line_profiler
kernprof -l -v game_state/graph_state.py
```

---

## API Contracts

### Graph State Format (JSON)

The `state.to_dict()` output is the **universal API contract**:

```json
{
  "nodes": {
    "turn": {
      "type": "turn",
      "number": 3,
      "active_player": "p1",
      "phase": "main"
    },
    "p1": {
      "type": "player",
      "lore": 5,
      "ink_available": 3,
      "ink_total": 4,
      "drops_available": 0
    },
    "Beast.27": {
      "type": "character",
      "card_name": "Beast - Hardheaded",
      "owner": "p1",
      "exerted": false,
      "damage": 0,
      "entered_turn": 2,
      "cost": 5
    }
  },
  "edges": [
    {
      "from": "Beast.27",
      "to": "p1",
      "type": "owned_by"
    },
    {
      "from": "Beast.27",
      "to": "play",
      "type": "in_zone"
    },
    {
      "from": "Beast.27",
      "to": "p1-lore",
      "type": "can_quest",
      "action_line": "q:Beast.27"
    }
  ],
  "metadata": {
    "turn": 3,
    "active_player": "p1",
    "node_count": 45,
    "edge_count": 78
  }
}
```

**This format is consumed by:**
- Visualizer (renders graph)
- ML training pipelines (feature extraction)
- AI agents (state observation)
- Game analysis tools (statistics, win rates)

**Anyone producing this format can drive the system.**

### HTTP API (server.py)

```
GET /state?line=N
  → Returns game state graph after processing line N

GET /log
  → Returns full log file with line numbers

GET /card-image/<card_name>
  → 302 redirect to card image URL

GET /graph-viewer
  → Serves interactive graph visualization HTML
```

---

## Future Roadmap

### Phase 2: Refactoring ✅ **COMPLETED 2025-10-23**

- [x] Extract `state.clear_action_edges()` method
- [x] Add action parser registry (replace if-elif chain with `log_parser/parsers.py`)
- [x] Extract action edge helpers (`_add_ink_action_edges`, etc.)
- [x] Add indexes for faster node lookups (`_cards_in_play_index`)
- [x] Document performance optimization opportunities
- [ ] Improve deck reconstruction (handle tutors, mulligans) - **Future work**

### Phase 3: ML Tooling

- [ ] Export functions for GNN libraries (PyG, DGL)
- [ ] State snapshot serialization to disk
- [ ] Training data generation pipeline
- [ ] Card text embeddings (using LLMs)
- [ ] Temporal graph sequence export

### Phase 4: Advanced Features

- [ ] Game tree forking for MCTS
- [ ] Incremental action edge updates (don't rebuild all)
- [ ] Separate structural vs action graphs
- [ ] Counterfactual logging ("could have done X")
- [ ] Metagraph of player choices across games

### Phase 5: Production Readiness

- [ ] Live game state tracking (replace log parser)
- [ ] Multi-game parallel replay
- [ ] Temporal graph database (Neo4j?)
- [ ] Real-time action prediction API
- [ ] Web-based deck builder integration

---

## Key Takeaways

1. **Graph is the API**: Everything speaks the graph format
2. **Log parser is replaceable**: Just one way to populate state
3. **Rules engine is independent**: Can be used standalone
4. **ML-first design**: GNN-ready, action edges = policy space
5. **Three clean layers**: rules_engine ← game_state ← log_parser

**The architecture supports:**
- Log replay (current)
- Live play (future)
- AI training (future)
- Game analysis (future)
- Rule validation (current)

**All using the same graph-native core.**
