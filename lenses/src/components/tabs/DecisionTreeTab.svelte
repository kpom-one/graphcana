<script>
  import { onMount } from 'svelte';

  export let gameDetails;
  export let selectedLine;

  let tree = null;
  let loading = false;
  let error = null;
  let containerElement;
  let lastScrolledLine = null;  // Track last line we scrolled to
  let lastLoadedGame = null;    // Track which game we loaded tree for
  let layout = { nodes: [], edges: [], width: 800, height: 400 };  // Cached layout
  let currentGameLines = null;  // Cached lines for layout

  // Layout constants
  const NODE_SPACING_X = 400;   // Horizontal spacing between states (wider for readability)
  const MAIN_PATH_Y = 100;      // Y position of main timeline
  const BRANCH_SPACING_Y = 35;  // Vertical spacing between alternative branches (unexplored)
  const EXPLORED_PATH_SPACING_Y = 200;  // Vertical spacing between diverging explored paths
  const BRANCH_LENGTH = 150;    // Length of alternative branch stubs
  const NODE_RADIUS = 8;

  // Only load tree when game changes, not on line changes
  $: if (gameDetails && gameDetails.gamename !== lastLoadedGame) {
    loadTree();
    lastLoadedGame = gameDetails.gamename;
    currentGameLines = gameDetails.lines;
  }

  // Only recompute layout when tree changes
  $: if (tree && currentGameLines) {
    layout = computeLayout(tree, currentGameLines);
  }

  // Scroll to selected line when it changes (but not on every layout update)
  $: if (selectedLine !== null && selectedLine !== lastScrolledLine && tree && containerElement && layout) {
    scrollToLine(selectedLine);
    lastScrolledLine = selectedLine;
  }

  function scrollToLine(lineIndex) {
    if (!containerElement || !layout) return;

    // Wait for DOM to fully render
    requestAnimationFrame(() => {
      // Find the actual node in the layout that matches this line
      // Prioritize nodes on the main timeline (Y=100)
      const nodesAtLine = layout.nodes.filter(n => n.line === lineIndex && !n.isAlternative);

      if (nodesAtLine.length === 0) return;

      // Pick the first one (should be main timeline if current game's path)
      const targetNode = nodesAtLine[0];
      const targetX = targetNode.x;

      // Scroll container to center the target node
      const containerWidth = containerElement.clientWidth;
      const scrollLeft = targetX - containerWidth / 2;

      containerElement.scrollTo({
        left: Math.max(0, scrollLeft),
        behavior: 'smooth'
      });
    });
  }

  async function loadTree() {
    if (!gameDetails) return;

    loading = true;
    error = null;

    try {
      // Load all games to find related ones (same base name)
      const gamesResponse = await fetch('/games');
      const gamesData = await gamesResponse.json();
      const allGames = gamesData.games || [];

      // Extract base game name (strip .fork, .log, etc)
      // "42-main" -> "42-main"
      // "42-main.10.fork" -> "42-main"
      // "42-main.13.fork" -> "42-main"
      let currentName = gameDetails.gamename || '42-main';
      const baseGameName = currentName.split('.')[0];

      // Find all related games (same base name)
      const relatedGameNames = allGames.filter(g => {
        const gBase = g.replace('.log', '').split('.')[0];
        return gBase === baseGameName;
      });

      // Sort so current game is first
      const currentGameFile = `${currentName}.log`;
      relatedGameNames.sort((a, b) => {
        if (a === currentGameFile) return -1;
        if (b === currentGameFile) return 1;
        return a.localeCompare(b);
      });

      // Load all related games
      const gamePromises = relatedGameNames.map(async (gameName) => {
        const name = gameName.replace('.log', '');
        const response = await fetch(`/games/${name}`);
        return await response.json();
      });

      const relatedGames = await Promise.all(gamePromises);

      // If we have multiple games, use multi-game format
      let requestBody;
      if (relatedGames.length > 1) {
        requestBody = {
          games: relatedGames.map(g => ({
            lines: g.lines,
            seed: g.seed,
            decks: g.decks
          }))
        };
      } else {
        // Single game format
        requestBody = {
          lines: gameDetails.lines,
          seed: gameDetails.seed,
          decks: gameDetails.decks
        };
      }

      const response = await fetch('/decision-tree', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(requestBody)
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Failed to load decision tree');
      }

      tree = await response.json();
    } catch (err) {
      console.error('Error loading decision tree:', err);
      error = err.message;
    } finally {
      loading = false;
    }
  }

  function computeLayout(tree, currentGameLines) {
    if (!tree) return { nodes: [], edges: [], width: 800, height: 400 };

    const layoutNodes = [];
    const layoutEdges = [];

    // Build map of line index -> action for current game
    const currentGameActions = {};
    if (currentGameLines) {
      currentGameLines.forEach((line, idx) => {
        currentGameActions[idx] = line.trim();
      });
    }

    // Track Y positions for each node (to handle diverging paths)
    const nodeYPositions = {}; // node_id -> Y position
    const processedNodes = new Set();

    // Start with initial state at main timeline
    const initialNode = tree.nodes.find(n => n.line === -1);
    if (!initialNode) return { nodes: [], edges: [], width: 800, height: 400 };

    // BFS to position nodes, tracking timeline splits
    const queue = [{node: initialNode, y: MAIN_PATH_Y}];
    processedNodes.add(initialNode.id);
    nodeYPositions[initialNode.id] = MAIN_PATH_Y;

    layoutNodes.push({
      ...initialNode,
      x: 0 * NODE_SPACING_X + 100,
      y: MAIN_PATH_Y,
      isMainTimeline: true
    });

    // Build adjacency map for BFS
    const edgesByFrom = {};
    tree.edges.forEach(edge => {
      if (!edgesByFrom[edge.from]) {
        edgesByFrom[edge.from] = [];
      }
      edgesByFrom[edge.from].push(edge);
    });

    while (queue.length > 0) {
      const {node, y} = queue.shift();
      const outgoingEdges = (edgesByFrom[node.id] || []).filter(e => e.to !== null);

      // Sort outgoing edges: current game's action first
      const nextActionInCurrentGame = currentGameActions[node.line + 1];
      outgoingEdges.sort((a, b) => {
        if (nextActionInCurrentGame) {
          const aIsCurrent = a.action === nextActionInCurrentGame;
          const bIsCurrent = b.action === nextActionInCurrentGame;
          if (aIsCurrent && !bIsCurrent) return -1;
          if (!aIsCurrent && bIsCurrent) return 1;
        }
        return b.weight - a.weight;
      });

      // Position target nodes
      outgoingEdges.forEach((edge, idx) => {
        const targetNode = tree.nodes.find(n => n.id === edge.to);
        if (!targetNode || processedNodes.has(targetNode.id)) return;

        // First edge stays on current timeline, others drop down
        const targetY = idx === 0 ? y : MAIN_PATH_Y + (idx) * EXPLORED_PATH_SPACING_Y;
        nodeYPositions[targetNode.id] = targetY;

        layoutNodes.push({
          ...targetNode,
          x: (targetNode.line + 1) * NODE_SPACING_X + 100,
          y: targetY,
          isMainTimeline: targetY === MAIN_PATH_Y
        });

        queue.push({node: targetNode, y: targetY});
        processedNodes.add(targetNode.id);
      });
    }

    // Group unexplored edges by source node to index them
    const unexploredBySource = {};
    tree.edges.forEach(edge => {
      if (edge.to === null) {
        if (!unexploredBySource[edge.from]) {
          unexploredBySource[edge.from] = [];
        }
        unexploredBySource[edge.from].push(edge);
      }
    });

    // Draw all edges
    tree.edges.forEach(edge => {
      const sourceNode = layoutNodes.find(n => n.id === edge.from);
      if (!sourceNode) return;

      if (edge.to !== null) {
        // Explored edge - connects to another state
        const targetNode = layoutNodes.find(n => n.id === edge.to);
        if (!targetNode) return;

        // If nodes are on same timeline, draw horizontal
        if (sourceNode.y === targetNode.y) {
          layoutEdges.push({
            ...edge,
            x1: sourceNode.x,
            y1: sourceNode.y,
            x2: targetNode.x,
            y2: targetNode.y,
            type: 'explored'
          });
        } else {
          // Different timelines - draw vertical then horizontal
          layoutEdges.push({
            ...edge,
            x1: sourceNode.x,
            y1: sourceNode.y,
            x2: sourceNode.x,
            y2: targetNode.y,
            type: 'explored',
            isVertical: true
          });
          layoutEdges.push({
            ...edge,
            x1: sourceNode.x,
            y1: targetNode.y,
            x2: targetNode.x,
            y2: targetNode.y,
            type: 'explored',
            isHorizontal: true
          });
        }
      } else {
        // Unexplored edge - just a stub
        // Find index of this edge among unexplored edges from this source
        const altIndex = unexploredBySource[edge.from].indexOf(edge);
        const branchY = sourceNode.y + (altIndex + 1) * BRANCH_SPACING_Y;
        const branchEndX = sourceNode.x + BRANCH_LENGTH;

        layoutEdges.push({
          ...edge,
          x1: sourceNode.x,
          y1: sourceNode.y,
          x2: sourceNode.x,
          y2: branchY,
          type: 'unexplored',
          isVertical: true
        });

        layoutEdges.push({
          ...edge,
          x1: sourceNode.x,
          y1: branchY,
          x2: branchEndX,
          y2: branchY,
          type: 'unexplored',
          isHorizontal: true
        });

        layoutNodes.push({
          id: `${edge.from}-alt-${edge.action}`,
          x: branchEndX,
          y: branchY,
          isAlternative: true,
          action: edge.action
        });
      }
    });

    // Calculate canvas size
    const maxX = Math.max(...layoutNodes.map(n => n.x)) + 200;
    const maxY = Math.max(...layoutNodes.map(n => n.y)) + 100;

    return {
      nodes: layoutNodes,
      edges: layoutEdges,
      width: Math.max(maxX, 1200),
      height: Math.max(maxY, 500)
    };
  }

  function formatStateSummary(node) {
    if (!node.summary) return '';
    const s = node.summary;
    // Line is 0-indexed internally, display as 1-indexed
    // line -1 is initial state (show as L0), line 0 is after first action (show as L1)
    const displayLine = node.line + 1;
    return `T${s.turn} L${displayLine}`;
  }

  function formatActionLabel(action) {
    // Use raw log lines - no formatting
    return action;
  }
</script>

<div class="decision-tree">
  {#if loading}
    <div class="loading">Loading decision tree...</div>
  {:else if error}
    <div class="error">Error: {error}</div>
  {:else if layout}
    <div class="tree-container" bind:this={containerElement}>
      <svg width={layout.width} height={layout.height}>
        <!-- Draw edges first (behind nodes) -->
        {#each layout.edges as edge, i (edge.from + '-' + edge.action + '-' + i)}
          <g class="edge" class:explored={edge.type === 'explored'} class:unexplored={edge.type === 'unexplored'}>
            <line
              x1={edge.x1}
              y1={edge.y1}
              x2={edge.x2}
              y2={edge.y2}
              stroke-width={edge.type === 'explored' ? Math.max(2, edge.weight * 2) : 1.5}
            />
            <!-- Show label on horizontal edges only (not vertical drops) -->
            {#if !edge.isVertical}
              <text
                x={(edge.x1 + edge.x2) / 2}
                y={edge.y1 - 10}
                class="action-label"
                class:explored={edge.type === 'explored'}
                class:unexplored={edge.type === 'unexplored'}
                text-anchor="middle"
              >
                {formatActionLabel(edge.action)}
              </text>
            {/if}
          </g>
        {/each}

        <!-- Draw nodes -->
        {#each layout.nodes as node (node.id)}
          <g class="node"
             class:alternative={node.isAlternative}
             class:main={node.isMainTimeline}
             class:selected={node.isMainTimeline && node.line === selectedLine}
             transform="translate({node.x}, {node.y})">
            <circle r={NODE_RADIUS} />
            {#if !node.isAlternative}
              <!-- State nodes (main timeline and explored branches) - show turn/line below -->
              <text x="0" y="25" class="node-label" text-anchor="middle">
                {formatStateSummary(node)}
              </text>
            {:else}
              <!-- Alternative branch ends (unexplored stubs) - no label, action is on edge -->
            {/if}
          </g>
        {/each}

        <!-- Draw timeline axis -->
        <line
          x1="30"
          y1={MAIN_PATH_Y}
          x2={layout.width - 50}
          y2={MAIN_PATH_Y}
          class="timeline-axis"
        />
        <text x="10" y={MAIN_PATH_Y + 5} class="axis-label">T0</text>
      </svg>
    </div>

    <!-- State detail panel (show selected state info) -->
    {#if tree && tree.nodes[0]}
      <div class="state-detail">
        <h3>State Details</h3>
        <div class="stats">
          <div class="stat-group">
            <h4>Player 1</h4>
            <table>
              <tr><td>Lore:</td><td>{tree.nodes[0].summary.lore.p1} / 20</td></tr>
              <tr><td>Ink:</td><td>{tree.nodes[0].summary.ink.p1}</td></tr>
              <tr><td>Hand:</td><td>{tree.nodes[0].summary.zone_counts.p1.hand}</td></tr>
              <tr><td>Deck:</td><td>{tree.nodes[0].summary.zone_counts.p1.deck}</td></tr>
              <tr><td>In Play:</td><td>{tree.nodes[0].summary.zone_counts.p1.play}</td></tr>
              <tr><td>Discard:</td><td>{tree.nodes[0].summary.zone_counts.p1.discard}</td></tr>
              <tr><td>Inkwell:</td><td>{tree.nodes[0].summary.zone_counts.p1.inkwell}</td></tr>
            </table>
          </div>
          <div class="stat-group">
            <h4>Player 2</h4>
            <table>
              <tr><td>Lore:</td><td>{tree.nodes[0].summary.lore.p2} / 20</td></tr>
              <tr><td>Ink:</td><td>{tree.nodes[0].summary.ink.p2}</td></tr>
              <tr><td>Hand:</td><td>{tree.nodes[0].summary.zone_counts.p2.hand}</td></tr>
              <tr><td>Deck:</td><td>{tree.nodes[0].summary.zone_counts.p2.deck}</td></tr>
              <tr><td>In Play:</td><td>{tree.nodes[0].summary.zone_counts.p2.play}</td></tr>
              <tr><td>Discard:</td><td>{tree.nodes[0].summary.zone_counts.p2.discard}</td></tr>
              <tr><td>Inkwell:</td><td>{tree.nodes[0].summary.zone_counts.p2.inkwell}</td></tr>
            </table>
          </div>
        </div>
      </div>
    {/if}
  {/if}
</div>

<style>
  .decision-tree {
    padding: 20px;
    height: 100%;
    display: flex;
    flex-direction: column;
    gap: 20px;
  }

  .tree-container {
    flex: 1;
    overflow: auto;
    background: #0a0a0a;
    border: 1px solid #333;
    border-radius: 4px;
  }

  svg {
    display: block;
  }

  .timeline-axis {
    stroke: #333;
    stroke-width: 1;
    stroke-dasharray: 2;
  }

  .axis-label {
    fill: #666;
    font-size: 10px;
    font-family: monospace;
  }

  .edge line {
    stroke-width: 2;
  }

  .edge.explored line {
    stroke: #3b82f6;
    /* Stroke width will be set dynamically based on weight */
  }

  .edge.unexplored line {
    stroke: #4b5563;
    stroke-width: 1.5;
    stroke-dasharray: 4 2;
  }

  .node circle {
    stroke-width: 2;
  }

  .node.main circle {
    fill: #3b82f6;
    stroke: #60a5fa;
  }

  .node.alternative circle {
    fill: #4b5563;
    stroke: #6b7280;
    r: 5;
  }

  .node-label {
    fill: #d1d5db;
    font-size: 12px;
    font-family: 'Courier New', monospace;
    font-weight: bold;
  }

  .alt-label {
    fill: #9ca3af;
    font-size: 11px;
    font-family: 'Courier New', monospace;
  }

  .action-label {
    font-size: 10px;
    font-family: 'Courier New', monospace;
  }

  .action-label.explored {
    fill: #93c5fd;
    font-weight: 600;
  }

  .action-label.unexplored {
    fill: #6b7280;
    font-size: 9px;
  }

  .node.selected circle {
    fill: #fbbf24;
    stroke: #fcd34d;
    stroke-width: 3;
  }

  .state-detail {
    background: #1a1a1a;
    border: 1px solid #333;
    border-radius: 4px;
    padding: 15px;
    max-height: 300px;
    overflow-y: auto;
  }

  .state-detail h3 {
    margin: 0 0 15px 0;
    color: #e5e7eb;
    font-size: 14px;
  }

  .stats {
    display: flex;
    gap: 30px;
  }

  .stat-group {
    flex: 1;
  }

  .stat-group h4 {
    margin: 0 0 8px 0;
    color: #9ca3af;
    font-size: 12px;
    text-transform: uppercase;
  }

  .stat-group table {
    width: 100%;
    font-size: 12px;
    color: #d1d5db;
  }

  .stat-group td {
    padding: 2px 8px 2px 0;
  }

  .stat-group td:first-child {
    color: #9ca3af;
    width: 60px;
  }

  .loading, .error {
    padding: 40px;
    text-align: center;
    color: #9ca3af;
  }

  .error {
    color: #ef4444;
  }
</style>
