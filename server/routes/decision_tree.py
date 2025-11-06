"""
Decision tree endpoint - shows timeline of states with branching alternatives.

Creates a git-tree-like view where:
- Main timeline (horizontal) shows states in execution order
- Branches (vertical) show alternative actions not taken
- Each state has minimal summary info for visualization

POST /decision-tree
Body: {
    "lines": ["s:t1", "i:card-name", "pass"],
    "seed": 42,
    "decks": {"p1": "blurple", "p2": "yellow-steel"}
}

Returns: {
    "nodes": [
        {
            "id": "s0",
            "line": -1,
            "summary": {
                "turn": 0,
                "active_player": "p1",
                "lore": {"p1": 0, "p2": 0},
                "zone_counts": {...},
                "in_play": {...}
            }
        }
    ],
    "edges": [
        {
            "from": "s0",
            "to": "s1",
            "action": "s:t1",
            "taken": true,
            "weight": 1
        },
        {
            "from": "s0",
            "to": null,
            "action": "i:other-card",
            "taken": false,
            "weight": 0
        }
    ]
}
"""

from flask import Blueprint, request, jsonify
import copy

from log_parser import initialize_game_state
from log_parser.orchestrator import parse_action
from data.decks import get_deck
from constants import Zone

bp = Blueprint('decision_tree', __name__)


def extract_all_legal_actions(state):
    """
    Extract all legal actions from state by reading action edges.

    Returns list of action strings in log DSL format.
    Action edges already have action_line property set by action_space.py.
    """
    actions = []

    # Get all edges from the graph
    for u, v, key, data in state.G.edges(data=True, keys=True):
        edge_type = data.get('type', '')

        # Action edges are those with type starting with "can_"
        if edge_type.startswith('can_'):
            # Get the action_line that was set by action_space.py
            action_line = data.get('action_line')
            if action_line and action_line not in actions:
                actions.append(action_line)

    # Debug: log action breakdown by type
    ink_actions = [a for a in actions if a.startswith('i:')]
    play_actions = [a for a in actions if a.startswith('p:')]
    quest_actions = [a for a in actions if a.startswith('q:')]
    pass_actions = [a for a in actions if a == 'pass']

    if len(actions) > 0:
        print(f"  Legal actions: {len(actions)} total (ink:{len(ink_actions)}, play:{len(play_actions)}, quest:{len(quest_actions)}, pass:{len(pass_actions)})")
        if len(ink_actions) > 0:
            print(f"    Ink options: {ink_actions[:3]}{'...' if len(ink_actions) > 3 else ''}")

    return actions


def get_state_summary(state):
    """
    Extract minimal state information for visualization.

    Returns dict with:
    - turn number
    - active player
    - lore for each player
    - zone counts for each player
    - cards in play for each player
    """
    # Get turn info
    turn_node = state.G.nodes.get('turn', {})
    turn = turn_node.get('number', 0)
    active_player = turn_node.get('active_player', 'p1')

    # Get lore for each player
    p1_lore = state.queries.get_player_lore('p1')
    p2_lore = state.queries.get_player_lore('p2')

    # Get zone counts
    def get_zone_counts(player_id):
        return {
            'hand': len(state.queries.get_cards_in_zone(player_id, Zone.HAND)),
            'deck': len(state.queries.get_cards_in_zone(player_id, Zone.DECK)),
            'play': len(state.queries.get_cards_in_play(player_id)),
            'discard': len(state.queries.get_cards_in_zone(player_id, Zone.DISCARD)),
            'inkwell': len(state.queries.get_cards_in_zone(player_id, Zone.INKWELL))
        }

    # Get cards in play (instance IDs)
    p1_in_play = state.queries.get_cards_in_play('p1')
    p2_in_play = state.queries.get_cards_in_play('p2')

    # Get ink available
    p1_node = state.G.nodes.get('p1', {})
    p2_node = state.G.nodes.get('p2', {})
    p1_ink = p1_node.get('ink_available', 0)
    p2_ink = p2_node.get('ink_available', 0)

    return {
        'turn': turn,
        'active_player': active_player,
        'lore': {'p1': p1_lore, 'p2': p2_lore},
        'ink': {'p1': p1_ink, 'p2': p2_ink},
        'zone_counts': {
            'p1': get_zone_counts('p1'),
            'p2': get_zone_counts('p2')
        },
        'in_play': {
            'p1': p1_in_play,
            'p2': p2_in_play
        }
    }


@bp.route('/decision-tree', methods=['POST'])
def generate_decision_tree():
    """
    Generate decision tree for one or more games.

    Request can be:
    1. Single game: {lines: [...], seed: X, decks: {...}}
    2. Multiple games: {games: [{lines: [...], seed: X, decks: {...}}, ...]}

    Shows actual execution paths + all alternatives at each decision point.
    Shared paths have higher weight (edge thickness).
    """
    data = request.get_json()

    # Validate request
    if not data:
        return jsonify({'error': 'Missing request body'}), 400

    # Check if this is multi-game format
    if 'games' in data:
        # Multi-game format
        games_data = data['games']
        if not isinstance(games_data, list):
            return jsonify({'error': 'games must be a list'}), 400

        # Build tree for each game
        all_trees = []
        for game_data in games_data:
            if 'lines' not in game_data or 'seed' not in game_data or 'decks' not in game_data:
                return jsonify({'error': 'Each game must have lines, seed, and decks'}), 400

            # Load decks
            try:
                decklists = {}
                for player_id, deck_name in game_data['decks'].items():
                    decklists[player_id] = get_deck(deck_name)
            except FileNotFoundError as e:
                return jsonify({'error': str(e)}), 404
            except Exception as e:
                return jsonify({'error': f'Failed to load decks: {str(e)}'}), 500

            # Build tree for this game
            try:
                tree = build_decision_tree(decklists, game_data['seed'], game_data['lines'])
                all_trees.append(tree)
            except Exception as e:
                import traceback
                traceback.print_exc()
                return jsonify({'error': f'Failed to build tree: {str(e)}'}), 500

        # Merge trees
        merged_tree = merge_decision_trees(all_trees)
        return jsonify(merged_tree)

    else:
        # Single game format (backward compat)
        if 'lines' not in data:
            return jsonify({'error': 'Missing lines field'}), 400

        if 'seed' not in data:
            return jsonify({'error': 'Missing seed field'}), 400

        if 'decks' not in data:
            return jsonify({'error': 'Missing decks field'}), 400

        log_lines = data['lines']
        seed = data['seed']
        deck_names = data['decks']

        # Load decks
        try:
            decklists = {}
            for player_id, deck_name in deck_names.items():
                decklists[player_id] = get_deck(deck_name)
        except FileNotFoundError as e:
            return jsonify({'error': str(e)}), 404
        except Exception as e:
            return jsonify({'error': f'Failed to load decks: {str(e)}'}), 500

        # Build tree
        try:
            tree = build_decision_tree(decklists, seed, log_lines)
            return jsonify(tree)
        except Exception as e:
            import traceback
            traceback.print_exc()
            return jsonify({'error': f'Failed to build tree: {str(e)}'}), 500


def merge_decision_trees(trees):
    """
    Merge multiple decision trees, sharing nodes when paths converge.

    Tracks path history - if multiple games took the same sequence of actions,
    they share the same state node. When paths diverge, create separate nodes.

    Args:
        trees: List of decision tree dicts

    Returns:
        Merged tree dict with shared and diverged paths
    """
    if not trees:
        return {'nodes': [], 'edges': [], 'metadata': {}}

    if len(trees) == 1:
        return trees[0]

    # Build path signatures for each node in each game
    # path_sig = sequence of actions taken to reach this state
    for game_idx, tree in enumerate(trees):
        # Build action sequence for each node
        edges_by_to = {}
        for edge in tree['edges']:
            if edge['to'] is not None:
                edges_by_to[edge['to']] = edge

        # Compute path signature for each node
        for node in tree['nodes']:
            path = []
            current = node['id']

            # Walk backwards through edges to build path
            while current in edges_by_to:
                edge = edges_by_to[current]
                path.insert(0, edge['action'])
                current = edge['from']

            node['path_sig'] = '|'.join(path)
            node['game_idx'] = game_idx

    # Group nodes by (line, path_sig) - nodes with same path at same line are identical
    merged_nodes_map = {}  # (line, path_sig) -> merged node
    node_mapping = {}  # (game_idx, old_node_id) -> merged_node_id

    for game_idx, tree in enumerate(trees):
        for node in tree['nodes']:
            key = (node['line'], node['path_sig'])

            if key not in merged_nodes_map:
                # Create new merged node
                merged_node_id = f"s{len(merged_nodes_map)}"
                merged_nodes_map[key] = {
                    **node,
                    'id': merged_node_id,
                    'games': [game_idx]
                }
            else:
                # Add this game to existing node
                merged_nodes_map[key]['games'].append(game_idx)

            # Track mapping from old to new ID
            node_mapping[(game_idx, node['id'])] = merged_nodes_map[key]['id']

    # Merge edges - key by (from, action) so explored/unexplored versions of same action merge
    merged_edges_map = {}  # (from, action) -> edge with weight

    for game_idx, tree in enumerate(trees):
        for edge in tree['edges']:
            from_id = node_mapping.get((game_idx, edge['from']))
            to_id = node_mapping.get((game_idx, edge['to'])) if edge['to'] else None

            if not from_id:
                continue

            edge_key = (from_id, edge['action'])

            if edge_key in merged_edges_map:
                # Edge exists - increment weight
                merged_edges_map[edge_key]['weight'] += 1
                # If this edge is explored and the existing one isn't, upgrade to explored
                if to_id is not None and merged_edges_map[edge_key]['to'] is None:
                    merged_edges_map[edge_key]['to'] = to_id
                    merged_edges_map[edge_key]['taken'] = True
            else:
                merged_edges_map[edge_key] = {
                    'from': from_id,
                    'to': to_id,
                    'action': edge['action'],
                    'taken': edge['taken'],
                    'weight': 1
                }

    return {
        'nodes': list(merged_nodes_map.values()),
        'edges': list(merged_edges_map.values()),
        'metadata': {
            'total_states': len(merged_nodes_map),
            'total_edges': len(merged_edges_map),
            'games_merged': len(trees)
        }
    }


def build_decision_tree(decklists, seed, log_lines):
    """
    Build decision tree by replaying log and recording alternatives.

    Algorithm:
    1. Start with initial state (T0)
    2. For each log line:
       a. Get all legal actions at current state
       b. Identify which action was taken (from log)
       c. Create edges: taken (to next state) + alternatives (to null)
       d. Execute taken action to get next state
    3. Return tree structure
    """
    nodes = []
    edges = []

    # Initialize game state
    state = initialize_game_state(decklists=decklists, seed=seed)

    # Add initial state (T0)
    nodes.append({
        'id': 's0',
        'line': -1,
        'summary': get_state_summary(state)
    })

    current_state_id = 's0'
    state_counter = 1

    # Process each log line
    for line_idx, log_line in enumerate(log_lines):
        taken_action = log_line.strip()

        # Execute the action to get next state
        next_state = copy.deepcopy(state)
        active_player = next_state.queries.get_active_player()

        try:
            parse_action(taken_action, next_state, active_player, line_idx)
        except Exception as e:
            print(f"Error parsing action '{taken_action}' at line {line_idx}: {e}")
            # Continue anyway to show what we have

        # Create next state node
        next_state_id = f's{state_counter}'
        nodes.append({
            'id': next_state_id,
            'line': line_idx,
            'summary': get_state_summary(next_state)
        })

        # Add taken edge
        edges.append({
            'from': current_state_id,
            'to': next_state_id,
            'action': taken_action,
            'taken': True,
            'weight': 1
        })

        # Get alternatives from the NEXT state (after this action executed)
        # This shows "what could we do from here?"

        # Skip alternatives only if we've reached the end of the log
        if line_idx + 1 < len(log_lines):
            next_taken = log_lines[line_idx + 1].strip()

            # Get all legal actions from the next state
            legal_actions = extract_all_legal_actions(next_state)

            alternatives_added = 0
            for action in legal_actions:
                # Don't include the action that was actually taken
                if action.strip() != next_taken:
                    edges.append({
                        'from': next_state_id,
                        'to': None,
                        'action': action,
                        'taken': False,
                        'weight': 0
                    })
                    alternatives_added += 1

            # Debug logging
            if len(legal_actions) > 0:
                print(f"State after line {line_idx} ('{taken_action}'): {alternatives_added} alternatives from {len(legal_actions)} legal actions")
            elif alternatives_added == 0 and len(legal_actions) == 1:
                print(f"State after line {line_idx} ('{taken_action}'): No alternatives (only legal action was taken)")

        # Move to next state
        state = next_state
        current_state_id = next_state_id
        state_counter += 1

    # Return tree structure
    return {
        'nodes': nodes,
        'edges': edges,
        'metadata': {
            'total_states': len(nodes),
            'total_actions': len(log_lines),
            'total_alternatives': sum(1 for e in edges if not e['taken'])
        }
    }
