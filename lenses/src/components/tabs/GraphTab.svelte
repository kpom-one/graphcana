<script>
  import { onMount, onDestroy } from 'svelte';
  import { CONFIG } from '../../lib/graphConfig.js';
  import {
    getNodePosition,
    shouldShowNode,
    getNodeStyle,
    getEdgeStyle,
  } from '../../lib/graphLayout.js';
  import CardPreview from '../CardPreview.svelte';

  export let graphState;

  let container;
  let network = null;
  let visLoaded = false;
  let lastGraphState = null;
  let hoveredCard = null;

  // Load vis.js from CDN
  onMount(() => {
    if (window.vis) {
      visLoaded = true;
      return;
    }

    const script = document.createElement('script');
    script.src = 'https://unpkg.com/vis-network/standalone/umd/vis-network.min.js';
    script.onload = () => {
      visLoaded = true;
    };
    document.head.appendChild(script);
  });

  onDestroy(() => {
    if (network) {
      network.destroy();
      network = null;
    }
  });

  // Re-render when graphState changes (prevent double-render)
  $: if (graphState && visLoaded && container && graphState !== lastGraphState) {
    lastGraphState = graphState;
    renderGraph();
  }

  function renderGraph() {
    if (!graphState || !window.vis || !container) {
      console.log('Cannot render:', { graphState: !!graphState, vis: !!window.vis, container: !!container });
      return;
    }

    console.log('Rendering graph with', Object.keys(graphState.nodes || {}).length, 'nodes');

    const nodes = Object.entries(graphState.nodes || {})
      .filter(([nodeId, node]) => shouldShowNode(node, nodeId))
      .map(([nodeId, node]) => {
        const pos = getNodePosition(node, nodeId, graphState);
        const style = getNodeStyle(node, nodeId, graphState);
        console.log('Node', nodeId, 'pos:', pos, 'style:', style);
        return { ...style, x: pos.x, y: pos.y, physics: false };
      });

    console.log('Visible nodes:', nodes.length);

    const visibleNodeIds = new Set(nodes.map((n) => n.id));
    const edges = (graphState.edges || [])
      .filter(
        (edge) => visibleNodeIds.has(edge.from) && visibleNodeIds.has(edge.to)
      )
      .map((edge, idx) => getEdgeStyle(edge, `edge-${idx}`));

    // Add active player edge
    const activePlayer = graphState.metadata?.active_player;
    if (activePlayer && visibleNodeIds.has('turn') && visibleNodeIds.has(activePlayer)) {
      edges.push({
        id: "turn-active",
        from: "turn",
        to: activePlayer,
        color: { color: "#ff9d4a" },
        width: 2,
        dashes: false,
        arrows: "to",
        hidden: false,
      });
    }

    const data = { nodes, edges };
    console.log('Final data:', { nodeCount: nodes.length, edgeCount: edges.length });

    if (!network) {
      network = new window.vis.Network(container, data, CONFIG.visOptions);
      console.log('Network created');

      // Disable canvas image smoothing for crisp images
      setTimeout(() => {
        const canvas = container.querySelector('canvas');
        if (canvas) {
          const ctx = canvas.getContext('2d');
          ctx.imageSmoothingEnabled = false;
          ctx.webkitImageSmoothingEnabled = false;
          ctx.mozImageSmoothingEnabled = false;
          ctx.msImageSmoothingEnabled = false;
          // Force a redraw
          network.redraw();
        }
      }, 50);

      // Set up hover events
      setupHoverEvents();

      // Fit the network to show all nodes
      setTimeout(() => {
        network.fit({
          animation: false
        });
      }, 100);
    } else {
      network.setData(data);
      console.log('Network data updated');
      // Fit after data update too
      setTimeout(() => {
        network.fit({
          animation: false
        });
      }, 100);
    }
  }

  function setupHoverEvents() {
    if (!network) return;

    network.on('hoverNode', (params) => {
      const nodeId = params.node;
      const node = graphState.nodes[nodeId];

      if (!node) return;

      // Show card preview for card nodes
      if ((node.type === 'character' || node.type === 'item' ||
           node.type === 'card_in_zone' || node.type === 'potential_play') &&
          node.card_name) {
        hoveredCard = {
          nodeId,
          node,
          cardName: node.card_name
        };
      }
    });

    network.on('blurNode', () => {
      hoveredCard = null;
    });
  }
</script>

<div class="graph-tab">
  <div bind:this={container} class="graph-container"></div>
  <CardPreview card={hoveredCard} />
</div>

<style>
  .graph-tab {
    width: 100%;
    height: 100%;
    display: flex;
    flex-direction: column;
    overflow: hidden;
    position: relative;
  }

  .graph-container {
    width: 100%;
    height: 100%;
    border: 1px solid #444;
    background: #0a0a0a;
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
  }
</style>
