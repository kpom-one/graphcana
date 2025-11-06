# Project Instructions

## Server Management
- **NEVER** kill processes or manage servers (no `kill`, `pkill`, `killall`, `lsof -ti | xargs kill`, or any process termination commands)
- User manages the Flask server on port 8008
- Only test via `curl` commands
- If the server needs restarting, ASK the user - never do it yourself

## Code Style
- This is a Lorcana card game engine with graph-native state management
- Uses NetworkX MultiDiGraph for game state
- Placeholder cards (e.g., `p1_hand_0`, `p1_deck_0`) use wildcard matching when reconstruction is disabled

Read AGENT_BRIEFING.md
