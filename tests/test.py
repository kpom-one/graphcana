#!/usr/bin/env python3
"""
Generate and validate test fixtures from game logs.

This script generates graph state snapshots for each line of game logs.
Each fixture represents the graph state (nodes + edges) after processing N lines.

Usage:
    python generate_test_fixtures.py write   # Generate JSON fixtures from logs
    python generate_test_fixtures.py test    # Validate existing fixtures match current output
"""

import sys
import json
import urllib.request
import urllib.parse
from pathlib import Path


def parse_log_file(log_path):
    """Parse a log file and extract seed, decks, and action lines."""
    with open(log_path) as f:
        lines = [line.strip() for line in f if line.strip()]

    # First line should be a comment with metadata
    if not lines or not lines[0].startswith('#'):
        raise ValueError(f"Log file {log_path} missing metadata header")

    # Parse metadata: # seed:5 p1:blurple p2:yellow-steel
    metadata_line = lines[0][1:].strip()  # Remove '#' and whitespace
    parts = metadata_line.split()

    metadata = {}
    for part in parts:
        if ':' in part:
            key, value = part.split(':', 1)
            metadata[key] = value

    if 'seed' not in metadata or 'p1' not in metadata or 'p2' not in metadata:
        raise ValueError(f"Log file {log_path} missing required metadata (seed, p1, p2)")

    # Action lines are everything after the metadata
    action_lines = [line for line in lines[1:] if not line.startswith('#')]

    # Seed can be an integer or hex string - try to parse as int, otherwise keep as string
    seed = metadata['seed']
    try:
        seed = int(seed)
    except ValueError:
        pass  # Keep as string if not an integer

    return {
        'seed': seed,
        'decks': {'p1': metadata['p1'], 'p2': metadata['p2']},
        'lines': action_lines
    }


def call_generate_graph(lines, seed, decks):
    """Call the /generate-graph API to get graph state."""
    url = "http://localhost:8008/generate-graph"

    payload = {
        'lines': lines,
        'seed': seed,
        'decks': decks
    }

    try:
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode('utf-8'),
            headers={'Content-Type': 'application/json'}
        )
        with urllib.request.urlopen(req, timeout=30) as response:
            return json.loads(response.read().decode())
    except Exception as e:
        print(f"ERROR calling /generate-graph: {e}")
        return None


def get_fixture_path(game_name, line_num):
    """Get the path for a fixture file."""
    # Get the directory where this script is located (tests/)
    script_dir = Path(__file__).parent
    fixtures_dir = script_dir / "fixtures"
    fixtures_dir.mkdir(parents=True, exist_ok=True)
    return fixtures_dir / f"{game_name}_line{line_num}.json"


def write_mode():
    """Generate all fixture files from existing logs."""
    # Get the project root (parent of tests/)
    script_dir = Path(__file__).parent
    project_root = script_dir.parent
    games_dir = project_root / "data" / "games"
    log_files = sorted(games_dir.glob("*.log"))

    if not log_files:
        print("No log files found in data/games/")
        return 1

    total_fixtures = 0
    for log_path in log_files:
        game_name = log_path.stem  # filename without extension

        try:
            log_data = parse_log_file(log_path)
        except ValueError as e:
            print(f"SKIP {game_name}: {e}")
            continue

        line_count = len(log_data['lines'])
        print(f"\n{game_name}: {line_count} lines")

        # Generate fixtures for each line (including line 0 = initial state)
        for line_num in range(line_count + 1):
            print(f"  Writing {game_name} line {line_num}...", end=" ")

            # Get the lines up to this point
            lines_subset = log_data['lines'][:line_num]

            # Call API to generate graph state
            graph_state = call_generate_graph(
                lines_subset,
                log_data['seed'],
                log_data['decks']
            )

            if graph_state is None:
                print("FAILED")
                continue

            # Write fixture
            fixture_path = get_fixture_path(game_name, line_num)
            with open(fixture_path, 'w') as f:
                json.dump(graph_state, f, indent=2)

            print("OK")
            total_fixtures += 1

    print(f"\n✓ Generated {total_fixtures} fixture files in fixtures/")
    return 0


def test_mode():
    """Validate that existing fixtures match current API output."""
    # Get the directory where this script is located (tests/)
    script_dir = Path(__file__).parent
    fixtures_dir = script_dir / "fixtures"

    if not fixtures_dir.exists():
        print("No fixtures directory found. Run in 'write' mode first.")
        return 1

    fixture_files = sorted(fixtures_dir.glob("*.json"))

    if not fixture_files:
        print("No fixture files found in fixtures/")
        return 1

    # Get project root and games dir
    project_root = script_dir.parent
    games_dir = project_root / "data" / "games"

    # Parse all log files once
    log_data_cache = {}
    for log_path in games_dir.glob("*.log"):
        try:
            log_data_cache[log_path.stem] = parse_log_file(log_path)
        except ValueError as e:
            print(f"WARNING: Could not parse {log_path.stem}: {e}")

    passed = 0
    failed = 0

    for fixture_path in fixture_files:
        # Parse filename: {game_name}_line{line_num}.json
        name_parts = fixture_path.stem.split("_line")
        if len(name_parts) != 2:
            print(f"SKIP {fixture_path.name}: Invalid filename format")
            continue

        game_name = name_parts[0]
        try:
            line_num = int(name_parts[1])
        except ValueError:
            print(f"SKIP {fixture_path.name}: Invalid line number")
            continue

        # Get log data
        if game_name not in log_data_cache:
            print(f"SKIP {fixture_path.name}: No log file found for {game_name}")
            continue

        log_data = log_data_cache[game_name]

        # Validate line_num is in range
        if line_num > len(log_data['lines']):
            print(f"SKIP {fixture_path.name}: Line {line_num} exceeds log length {len(log_data['lines'])}")
            continue

        # Load expected fixture
        with open(fixture_path) as f:
            expected = json.load(f)

        # Generate current graph state
        lines_subset = log_data['lines'][:line_num]
        actual = call_generate_graph(
            lines_subset,
            log_data['seed'],
            log_data['decks']
        )

        if actual is None:
            print(f"FAIL {fixture_path.name}: API call failed")
            failed += 1
            continue

        # Compare
        if actual == expected:
            print(f"PASS {fixture_path.name}")
            passed += 1
        else:
            print(f"FAIL {fixture_path.name}: Graph state differs from fixture")
            failed += 1

    print(f"\n{passed} passed, {failed} failed")
    return 0 if failed == 0 else 1


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ['write', 'test']:
        print(__doc__)
        return 1

    mode = sys.argv[1]

    if mode == 'write':
        return write_mode()
    else:
        return test_mode()


if __name__ == '__main__':
    sys.exit(main())
