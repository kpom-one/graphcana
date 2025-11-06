# Lenses - Graphcana Frontend

**Svelte-based single-page application for game analysis and visualization.**

---

## Overview

Lenses is the UI layer for Graphcana, providing:
- **Games Lens**: Browse saved games, step through replays
- **Decks Lens**: View deck contents with card images
- **Graph Tab**: Network visualization of game state
- **Play Tab**: Board state renderer
- **Meta Tab**: Metagraph exploration

Built with Svelte 4, routed with navaid, visualized with vis-network and 3d-force-graph.

---

## Project Structure

```
lenses/
├── src/
│   ├── App.svelte              # Root component, routing
│   ├── lenses/                 # Top-level views
│   │   ├── Games.svelte        # Games browser
│   │   └── Decks.svelte        # Decks browser
│   ├── components/             # Reusable components
│   │   ├── Sidebar.svelte      # Navigation sidebar
│   │   ├── MetaBar.svelte      # Game metadata display
│   │   ├── TabBar.svelte       # Tab switcher
│   │   ├── CardPreview.svelte  # Hover card preview
│   │   ├── ActionSelector.svelte  # Bag ability selector
│   │   └── tabs/               # Tab content components
│   │       ├── OverviewTab.svelte
│   │       ├── GraphTab.svelte
│   │       ├── PlayTab.svelte
│   │       └── MetaTab.svelte
│   └── lib/                    # Utilities
│       ├── api.js              # Backend API client
│       ├── graphConfig.js      # vis-network configuration
│       └── graphLayout.js      # Graph layout algorithms
│
├── dist/                       # Built output (served by Flask)
├── public/                     # Static assets
├── package.json                # Dependencies
└── vite.config.js              # Build configuration
```

---

## Development

### Prerequisites

- Node.js 20+
- npm 9+

### Setup

```bash
cd lenses
npm install
```

### Build

**Production build** (served by Flask):
```bash
npm run build
# Output: dist/
```

**Development mode** (with hot reload):
```bash
npm run dev
# Opens: http://localhost:5173 (Vite dev server)
```

**Note:** User typically accesses Flask directly at `:8008`, which serves the built `dist/`. The Vite dev server at `:5173` is for frontend-only development.

---

## Components

### Top-Level Views

#### Games.svelte
**Path:** `lenses/src/lenses/Games.svelte`

**Purpose:** Main game browser and analysis interface

**Features:**
- List all saved games from database
- Navigation sidebar with game selector
- Log lines browser with line-by-line navigation
- Tabbed content area (Overview, Graph, Play, Meta)
- Game metadata display (seed, decks, line count)

**URL Routing:**
- `/lenses/games` - Games list
- `/lenses/games/:gamename` - Specific game
- `/lenses/games/:gamename/:tab` - Specific tab

**State Management:**
- Fetches game list from `/games`
- Loads game data from `/games/:name`
- Fetches graph state from `/generate-graph` for each line

#### Decks.svelte
**Path:** `lenses/src/lenses/Decks.svelte`

**Purpose:** Deck browser with card images

**Features:**
- List all `.dek` files
- Sidebar deck selector
- Grid layout with card images
- Card count badges

**URL Routing:**
- `/lenses/decks` - Decks list
- `/lenses/decks/:deckname` - Specific deck

---

### Tabs

#### OverviewTab.svelte
**Purpose:** High-level game statistics

**Displays:**
- Total lines in log
- Selected line number
- Player information (lore, ink, drops)
- Deck seed
- Log preview

#### GraphTab.svelte
**Purpose:** Network visualization of game state

**Uses:**
- vis-network for 2D graph rendering
- Custom layout algorithms (`lib/graphLayout.js`)
- Interactive node/edge selection
- Action edge highlighting

**Configuration:** `lib/graphConfig.js`

**Node Types:**
- Players (blue circles)
- Cards (card images)
- Zones (labeled boxes)
- Abilities (purple nodes)

**Edge Types:**
- Structural (solid): owned_by, in_zone
- Action (dashed): can_quest, can_play, can_challenge

#### PlayTab.svelte
**Purpose:** Visual game board representation

**Displays:**
- Player 1 area (top)
  - Hand cards
  - Play area (characters/items)
  - Zones (deck, discard, inkwell)
  - Lore counter
- Player 2 area (bottom)
  - Same layout, inverted
- Action selector (for bag abilities)

**Card rendering:**
- Uses `/card-image/:name` endpoint
- Hover for CardPreview popup
- Exerted cards shown rotated/grayed
- Damage counters overlay

#### MetaTab.svelte
**Purpose:** Metagraph visualization (experimental)

**Features:**
- 3D force-directed graph
- Instance ID tracking across time
- Turn-based filtering
- Card-specific highlighting

**Uses:** 3d-force-graph library

---

### Reusable Components

#### Sidebar.svelte
**Purpose:** Navigation and game/line selection

**Features:**
- Game list with delete buttons
- Log lines browser with markers:
  - ⭐ New branch points
  - ❌ Superseded lines
  - ⚠️ Unsaved lines
- Navigation controls (prev/next/clear/save/fork)
- Create game form

#### CardPreview.svelte
**Purpose:** Hover popup showing card details

**Displays:**
- Full card image
- Node ID
- Card type
- Owner

**Positioning:** Fixed bottom-left, appears on hover

#### ActionSelector.svelte
**Purpose:** Bag ability resolution UI

**Features:**
- Category buttons (damage, draw, exert, etc.)
- Action list with click handlers
- "Decline" option for optional abilities
- Turn indicator

**Used in:** PlayTab when bag has abilities

---

## Styling

### Global Styles

**Location:** `App.svelte` `<style>` block

**Key rules:**
- Dark theme (`#1a1a1a` background)
- Monospace fonts for code/data
- No global `image-rendering` overrides (fixed 2025-11-03)

### Component Styles

**Pattern:** Scoped styles in each `.svelte` file

**Common classes:**
- `.stat-row` - Metadata display
- `.card-image` - Card images
- `.nav-btn` - Navigation buttons

**Color Palette:**
- Background: `#0a0a0a`, `#1a1a1a`
- Borders: `#222`, `#333`, `#444`
- Text: `#e0e0e0`, `#666` (muted)
- Accent: `#4a90e2` (blue)
- Actions: `#4ade80` (green), `#d32f2f` (red), `#fbbf24` (yellow)

---

## API Integration

### API Client

**Location:** `lib/api.js`

**Functions:**
```javascript
// Games
fetchGamesList()          // GET /games
fetchGame(name)           // GET /games/:name
saveGame(data)            // POST /games
deleteGame(name)          // DELETE /games/:name (future)

// Graph generation
generateGraph(payload)    // POST /generate-graph

// Decks
fetchDecksList()          // GET /decks
fetchDeck(name)           // GET /decks/:name
```

**Usage:**
```javascript
import { fetchGame, generateGraph } from './lib/api.js';

const game = await fetchGame('5-test');
const graph = await generateGraph({
  lines: game.lines,
  seed: game.seed,
  decks: game.decks
});
```

---

## Graph Visualization

### vis-network (GraphTab)

**Config:** `lib/graphConfig.js`

**Key settings:**
- `physics: false` - Static layout
- `interpolation: true` - High-quality image scaling (fixed 2025-11-03)
- `nodes.shape: 'image'` - Card images as nodes
- `edges.smooth: true` - Curved edges

**Layout:** `lib/graphLayout.js`

**Functions:**
- `getNodePosition(node, nodeId, graphData)` - Position calculation
- `getNodeStyle(node, nodeId, graphData)` - Node appearance
- `getCardsInPlay(graphData, owner)` - Query helper

**Custom positioning:**
- Players: Fixed horizontal positions
- Zones: Fixed vertical positions
- Cards in play: Vertical stack by owner
- Cards in hand: Vertical spread

### 3d-force-graph (MetaTab)

**Library:** `3d-force-graph` + `three.js`

**Features:**
- 3D force-directed layout
- Node click/hover interactions
- Camera controls (orbit, zoom)
- Instance ID tracking

---

## Build Configuration

### vite.config.js

**Key settings:**
```javascript
export default {
  plugins: [svelte()],
  build: {
    outDir: 'dist',
    assetsDir: 'assets'
  }
}
```

**Output:**
- `dist/index.html` - Entry point
- `dist/assets/*.js` - Bundled JavaScript
- `dist/assets/*.css` - Bundled styles

**Flask serves:** All files from `dist/` at `/lenses/*`

---

## Common Tasks

### Adding a New Tab

1. **Create component** in `src/components/tabs/`:
```svelte
<!-- MyTab.svelte -->
<script>
  export let graphState;
  export let gameDetails;
</script>

<div class="my-tab">
  <!-- Content -->
</div>

<style>
  .my-tab {
    padding: 1rem;
  }
</style>
```

2. **Import in Games.svelte**:
```javascript
import MyTab from './components/tabs/MyTab.svelte';
```

3. **Add to tab list**:
```javascript
const tabs = ['Overview', 'Graph', 'Play', 'Meta', 'My'];
```

4. **Add to tab switcher**:
```svelte
{#if selectedTab === 'My'}
  <MyTab {graphState} {gameDetails} {selectedLine} />
{/if}
```

5. **Build**:
```bash
npm run build
```

### Adding a New Top-Level View

1. **Create component** in `src/lenses/`:
```svelte
<!-- MyView.svelte -->
<script>
  // View logic
</script>

<div class="my-view">
  <!-- Content -->
</div>
```

2. **Add route in App.svelte**:
```javascript
import MyView from './lenses/MyView.svelte';

router = navaid('/', () => currentComponent = Games)
  .on('/lenses/my-view', () => currentComponent = MyView)
  .listen();
```

3. **Add nav link**:
```svelte
<a href="/lenses/my-view" on:click={(e) => navigate(e, '/lenses/my-view')}>
  My View
</a>
```

4. **Build and test**:
```bash
npm run build
# Open: http://localhost:8008/lenses/my-view
```

---

## Troubleshooting

### Changes Not Showing Up

**Problem:** Edited Svelte files but UI unchanged

**Solution:** Rebuild the frontend
```bash
cd lenses
npm run build
```

**Note:** Flask caches `dist/` in memory. Hard refresh (Cmd+Shift+R) or restart Flask if needed.

### Images Still Blurry

**Problem:** Card images pixelated (should be fixed as of 2025-11-03)

**Check:**
1. Verify `App.svelte` has no global `image-rendering: pixelated`
2. Verify `graphConfig.js` doesn't have `interpolation: false`
3. Rebuild: `npm run build`

**Root cause:** Global CSS overrides and vis.js interpolation settings forced pixelated rendering. Solution was to remove CSS overrides and enable browser default high-quality downscaling.

### API Errors in Console

**Problem:** Fetch errors in browser DevTools

**Check:**
1. Flask server running on `:8008`
2. Network tab shows 200 responses
3. CORS not an issue (same-origin)

**Debug:**
```bash
# Test API directly
curl http://localhost:8008/games
```

### Build Fails

**Problem:** `npm run build` errors

**Common causes:**
- Missing dependencies: Run `npm install`
- Syntax errors in `.svelte` files
- Import path typos

**Check:**
```bash
npm run build 2>&1 | grep ERROR
```

---

## Performance

### Current Metrics

- **Initial load:** ~500KB (JS + CSS)
- **Image loading:** On-demand per card
- **Graph rendering:** <100ms for 50-node graph
- **Tab switching:** Instant (no re-fetch)

### Optimization Opportunities

1. **Code splitting** - Lazy load tabs
2. **Image thumbnails** - Smaller images for PlayTab
3. **Virtual scrolling** - For large game lists
4. **Caching** - Store graph states in localStorage

**When to optimize:** After profiling shows bottlenecks

---

## Testing

### Manual Testing Checklist

**Games Lens:**
- [ ] List loads games from database
- [ ] Clicking game loads it
- [ ] Navigation buttons work (prev/next)
- [ ] Tab switching works
- [ ] Card hover shows preview

**Decks Lens:**
- [ ] List loads decks
- [ ] Clicking deck shows cards
- [ ] Images load correctly

**Graph Tab:**
- [ ] Nodes render at correct positions
- [ ] Edges show relationships
- [ ] Click/hover interactions work

**Play Tab:**
- [ ] Board layout correct
- [ ] Card images clear (not pixelated)
- [ ] Exerted cards shown correctly
- [ ] Damage counters display

---

## Future Enhancements

### Planned Features

- [ ] Live game state updates (WebSocket)
- [ ] Deck builder UI
- [ ] Game analysis tools (win rate, card usage)
- [ ] Export game as video/GIF
- [ ] Multiplayer view (split screen)

### Technical Improvements

- [ ] TypeScript migration
- [ ] Unit tests (Vitest)
- [ ] E2E tests (Playwright)
- [ ] Accessibility audit
- [ ] Mobile responsive design

---

## References

- **Svelte Docs:** https://svelte.dev/docs
- **vis-network:** https://visjs.github.io/vis-network/docs/network/
- **3d-force-graph:** https://github.com/vasturiano/3d-force-graph
- **Vite Docs:** https://vitejs.dev/guide/

---

**Maintained By:** Development Team
**Last Updated:** 2025-11-03
**Questions?** See [DOCS.md](../DOCS.md) for full documentation index
