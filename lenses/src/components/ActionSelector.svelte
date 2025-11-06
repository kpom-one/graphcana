<script>
  import { createEventDispatcher } from 'svelte';

  export let graphState;
  export let nextLine = null;
  export let onNavigateNext = null;

  const dispatch = createEventDispatcher();

  $: activePlayer = graphState?.metadata?.active_player || graphState?.nodes?.turn?.active_player;

  // Action edge types
  const actionEdgeTypes = [
    'can_quest', 'can_challenge', 'can_play', 'can_ink',
    'can_sing', 'can_be_sung', 'can_target', 'can_accept', 'can_decline', 'can_pass', 'can_start_turn'
  ];

  // Get all action edges
  $: actionEdges = (graphState?.edges || []).filter(e =>
    actionEdgeTypes.includes(e.type)
  );

  // Group actions by category
  $: actionCategories = {
    'quest': actionEdges.filter(e => e.type === 'can_quest'),
    'ink': actionEdges.filter(e => e.type === 'can_ink'),
    'play': actionEdges.filter(e => e.type === 'can_play' || e.type === 'can_be_sung'),
    'challenge': actionEdges.filter(e => e.type === 'can_challenge'),
    'other': actionEdges.filter(e =>
      ['can_target', 'can_accept', 'can_decline', 'can_sing', 'can_pass', 'can_start_turn'].includes(e.type)
    )
  };

  // Filter out next action from each category
  function filterNextAction(actions) {
    if (!nextLine) return actions;
    return actions.filter(edge => {
      const actionLine = edge.action_line || '';
      return actionLine !== nextLine;
    });
  }

  // All categories with counts (always show all)
  const allCategoryNames = ['quest', 'ink', 'play', 'challenge', 'other'];
  $: allCategories = allCategoryNames.map(name => {
    const filteredActions = filterNextAction(actionCategories[name]);
    return {
      name,
      actions: filteredActions,
      count: filteredActions.length
    };
  });

  // Calculate total actions for "all" category
  $: allFilteredActions = filterNextAction(actionEdges);
  $: totalActionsCount = allFilteredActions.length;

  // Format next action for display
  $: nextActionDisplay = nextLine ? `→ ${nextLine}` : null;

  // Selected category filter - default to 'all'
  let selectedCategory = 'all';

  // Displayed actions based on selected category
  $: displayedActions = selectedCategory === 'all'
    ? allFilteredActions
    : (allCategories.find(cat => cat.name === selectedCategory)?.actions || []);

  function formatActionLabel(edge) {
    const fromNode = graphState?.nodes?.[edge.from];
    const toNode = graphState?.nodes?.[edge.to];

    // Use action_line as the primary label
    return edge.action_line || `${edge.type}: ${edge.from} → ${edge.to}`;
  }

  function handleCategoryClick(categoryName) {
    selectedCategory = selectedCategory === categoryName ? null : categoryName;
  }

  function handleActionClick(edge) {
    // Emit event to parent component
    dispatch('actionClick', { actionLine: edge.action_line });
  }

  // Check if bag has triggers (only bag actions available)
  $: hasBagTriggers = Object.values(graphState?.nodes || {}).some(n => n.type === 'ability');
</script>

<div class="action-selector" class:opponent={activePlayer === 'p2'} class:you={activePlayer === 'p1'}>
  <div class="action-header">
    <span class="turn-indicator">{activePlayer === 'p1' ? 'Your' : "Opponent's"} Turn</span>
    {#if hasBagTriggers}
      <span class="bag-notice">Resolve abilities in bag</span>
    {/if}
  </div>

  <div class="action-categories">
    <button
      class="category-btn"
      class:active={selectedCategory === 'all'}
      on:click={() => handleCategoryClick('all')}
    >
      all ({totalActionsCount})
    </button>
    {#each allCategories as category}
      <button
        class="category-btn"
        class:active={selectedCategory === category.name}
        class:disabled={category.count === 0}
        on:click={() => handleCategoryClick(category.name)}
        disabled={category.count === 0}
      >
        {category.name} ({category.count})
      </button>
    {/each}
    {#if nextActionDisplay}
      <button class="category-btn next-action-btn" on:click={onNavigateNext} title="Click to navigate to next line">
        {nextActionDisplay}
      </button>
    {/if}
    {#if actionEdges.length === 0 && !hasBagTriggers && !nextLine}
      <button class="category-btn pass-btn" on:click={() => dispatch('actionClick', { actionLine: 'pass' })}>
        pass
      </button>
    {/if}
  </div>

  <div class="action-list">
    {#each displayedActions as edge (edge.from + edge.to + edge.type)}
      <div class="action-item" on:click={() => handleActionClick(edge)}>
        {formatActionLabel(edge)}
      </div>
    {/each}
  </div>
</div>

<style>
  .action-selector {
    background: #1a1a1a;
    border-radius: 8px;
    padding: 8px;
    border: 2px solid #333;
    height: 120px;
    display: flex;
    flex-direction: column;
  }

  .action-selector.opponent {
    border-color: #d32f2f;
  }

  .action-selector.you {
    border-color: #4a90e2;
  }

  .action-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 6px;
    font-size: 12px;
    font-weight: bold;
    color: #e0e0e0;
    flex-shrink: 0;
  }

  .turn-indicator {
    color: #ffd93d;
  }

  .bag-notice {
    background: #9d4aff;
    color: white;
    padding: 2px 6px;
    border-radius: 3px;
    font-size: 10px;
  }

  .next-action-btn {
    background: #4a90e2;
    border-color: #4a90e2;
    color: white;
    font-family: 'Courier New', monospace;
  }

  .next-action-btn:hover {
    background: #5aa0f2;
    border-color: #5aa0f2;
  }

  .action-categories {
    display: flex;
    gap: 4px;
    margin-bottom: 6px;
    flex-wrap: wrap;
    flex-shrink: 0;
  }

  .category-btn {
    background: #2a2a2a;
    color: #e0e0e0;
    border: 1px solid #444;
    border-radius: 3px;
    padding: 4px 10px;
    font-size: 11px;
    cursor: pointer;
    transition: all 0.2s;
    text-transform: uppercase;
    font-weight: 500;
  }

  .category-btn:hover:not(:disabled) {
    background: #3a3a3a;
    border-color: #666;
  }

  .category-btn.active {
    background: #4a90e2;
    border-color: #4a90e2;
    color: white;
  }

  .category-btn.disabled {
    background: #1a1a1a;
    color: #555;
    border-color: #333;
    cursor: not-allowed;
  }

  .category-btn.pass-btn {
    background: #666;
    color: white;
  }

  .action-list {
    display: flex;
    flex-wrap: wrap;
    gap: 4px;
    height: 60px;
    overflow-y: auto;
    flex-shrink: 0;
  }

  .action-item {
    background: #2a2a2a;
    padding: 4px 8px;
    border-radius: 3px;
    font-size: 11px;
    font-family: 'Courier New', monospace;
    color: #e0e0e0;
    cursor: pointer;
    border: 1px solid #444;
    transition: all 0.2s;
    white-space: nowrap;
  }

  .action-item:hover {
    background: #3a3a3a;
    border-color: #4a90e2;
  }
</style>
