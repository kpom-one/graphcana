<script>
  export let gameDetails;
  export let selectedLine;
  export let graphState;
</script>

<div class="overview-panel">
  <div class="stat-row">
    <span class="stat-label">Total Lines</span>
    <span class="stat-value">{gameDetails.lines.length}</span>
  </div>
  <div class="stat-row">
    <span class="stat-label">Selected Line</span>
    <span class="stat-value">L{selectedLine + 1}</span>
  </div>
  <div class="stat-row">
    <span class="stat-label">Players</span>
    <span class="stat-value">{Object.keys(gameDetails.decks).join(', ')}</span>
  </div>
  <div class="stat-row">
    <span class="stat-label">Seed</span>
    <span class="stat-value">{gameDetails.seed}</span>
  </div>
  {#if graphState}
    <div class="stat-row">
      <span class="stat-label">Graph Nodes</span>
      <span class="stat-value">{Object.keys(graphState.nodes || {}).length}</span>
    </div>
    <div class="stat-row">
      <span class="stat-label">Graph Edges</span>
      <span class="stat-value">{(graphState.edges || []).length}</span>
    </div>
    <pre class="log-preview">{gameDetails.lines.slice(0, selectedLine + 1).join('\n')}</pre>
    <pre class="log-preview">{JSON.stringify(graphState, null, 2)}</pre>
  {:else}
    <pre class="log-preview">No graph loaded - select a line to load graph state</pre>
  {/if}
</div>

<style>
  .overview-panel {
    display: flex;
    flex-direction: column;
    gap: 0.5rem;
  }

  .stat-row {
    display: flex;
    justify-content: space-between;
    padding: 0.4rem 0.5rem;
    background: #1a1a1a;
    border-radius: 2px;
  }

  .stat-label {
    color: #777;
    font-size: 0.8rem;
  }

  .stat-value {
    color: #fff;
    font-size: 0.8rem;
    font-weight: 500;
  }

  .log-preview {
    background: #0a0a0a;
    padding: 0.5rem;
    margin-top: 0.5rem;
    overflow: auto;
    color: #ddd;
    font-size: 0.8rem;
    line-height: 1.4;
    font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
    border: 1px solid #222;
    border-radius: 2px;
  }
</style>
