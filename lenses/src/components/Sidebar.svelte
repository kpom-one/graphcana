<script>
  export let games = [];
  export let selectedGame = null;
  export let gameDetails = null;
  export let selectedLine = null;
  export let unsavedLines = [];
  export let forkPoint = null;
  export let onGameSelect;
  export let onLineSelect;
  export let onClearUnsaved = null;
  export let onSaveUnsaved = null;
  export let onSaveAsNew = null;
  export let onCreateGame = null;
  export let onDeleteGame = null;
  export let gameLineCounts = {}; // Map of gamename -> line count

  let showSuperseded = true;  // Toggle for showing/hiding superseded lines
  let newGameSeed = '';

  // Combined log = saved lines + unsaved lines
  $: savedLineCount = gameDetails?.lines?.length || 0;
  $: allLines = gameDetails
    ? [...gameDetails.lines, ...unsavedLines]
    : [];

  // Helper to determine if a line is superseded (replaced by fork)
  function isSuperseded(index) {
    return forkPoint !== null && index > forkPoint && index < savedLineCount;
  }

  // Helper to determine if a line is from the new branch
  function isNewBranch(index) {
    return index >= savedLineCount && forkPoint !== null;
  }

  // Helper to get the display line number
  function getDisplayLineNumber(index) {
    // If we've forked and this is a new branch line, renumber from fork point
    if (forkPoint !== null && index >= savedLineCount) {
      // New branch starts at forkPoint + 1
      const positionInNewBranch = index - savedLineCount;
      return forkPoint + 1 + positionInNewBranch + 1;
    }
    // Otherwise use normal numbering
    return index + 1;
  }

  // Count superseded lines
  $: supersededCount = forkPoint !== null
    ? savedLineCount - forkPoint - 1
    : 0;

  // Map allLines index to combinedLines index
  // allLines = all saved + all unsaved (for display)
  // combinedLines = saved up to fork + unsaved (for navigation)
  function mapToCombinedIndex(allLinesIndex) {
    if (forkPoint === null) {
      // No fork, indices are the same
      return allLinesIndex;
    }

    // If clicking a superseded line, return null to signal we should clear fork
    if (allLinesIndex > forkPoint && allLinesIndex < savedLineCount) {
      return null;  // Superseded line
    }

    // If before or at fork point, index is the same
    if (allLinesIndex <= forkPoint) {
      return allLinesIndex;
    }

    // If in new branch (>= savedLineCount), map to position after fork point
    if (allLinesIndex >= savedLineCount) {
      const positionInNewBranch = allLinesIndex - savedLineCount;
      return forkPoint + 1 + positionInNewBranch;
    }

    return allLinesIndex;
  }

  // Reverse mapping: combinedLines index to allLines index (for highlighting)
  function mapToAllLinesIndex(combinedIndex) {
    if (combinedIndex === null || forkPoint === null) {
      return combinedIndex;
    }

    // If before or at fork point, index is the same
    if (combinedIndex <= forkPoint) {
      return combinedIndex;
    }

    // If after fork point, it's in the unsaved section
    // combinedLines: [0..forkPoint, unsaved[0], unsaved[1], ...]
    // allLines: [0..savedLineCount-1, unsaved[0], unsaved[1], ...]
    const positionInUnsaved = combinedIndex - forkPoint - 1;
    return savedLineCount + positionInUnsaved;
  }

  // Check if a given allLines index corresponds to the selected line
  $: selectedAllLinesIndex = mapToAllLinesIndex(selectedLine);

  // Calculate combinedLines length for bounds checking
  $: combinedLinesLength = forkPoint !== null
    ? (forkPoint + 1) + unsavedLines.length
    : savedLineCount + unsavedLines.length;

  // Handle line selection with fork awareness
  function handleLineClick(allLinesIndex) {
    const combinedIndex = mapToCombinedIndex(allLinesIndex);

    if (combinedIndex === null) {
      // Clicking a superseded line - clear fork and navigate to original line
      if (onClearUnsaved) {
        onClearUnsaved();
      }
      // After clearing fork, the index is just the allLinesIndex
      onLineSelect(allLinesIndex);
    } else {
      onLineSelect(combinedIndex);
    }
  }

  function goToFirst() {
    if (combinedLinesLength > 0) {
      onLineSelect(0);
    }
  }

  function goToPrevious() {
    if (selectedLine !== null && selectedLine > 0) {
      onLineSelect(selectedLine - 1);
    }
  }

  function goToNext() {
    if (selectedLine !== null && selectedLine < combinedLinesLength - 1) {
      onLineSelect(selectedLine + 1);
    }
  }

  function goToLast() {
    if (combinedLinesLength > 0) {
      onLineSelect(combinedLinesLength - 1);
    }
  }

  function handleClear() {
    if (onClearUnsaved) {
      onClearUnsaved();
    }
  }

  function handleSave() {
    if (onSaveUnsaved) {
      onSaveUnsaved();
    }
  }

  function handleSaveAsNew() {
    if (onSaveAsNew) {
      onSaveAsNew();
    }
  }

  function handleCreateGame() {
    if (onCreateGame && newGameSeed.trim() !== '') {
      onCreateGame(newGameSeed.trim());
      newGameSeed = '';  // Clear input after creating
    }
  }

  function handleSeedKeydown(event) {
    if (event.key === 'Enter') {
      handleCreateGame();
    }
  }

  function handleDeleteGame(gamename, event) {
    event.stopPropagation(); // Prevent game selection when clicking delete
    if (onDeleteGame) {
      onDeleteGame(gamename);
    }
  }

  function canDeleteGame(gamename) {
    const lineCount = gameLineCounts[gamename];
    return lineCount !== undefined && lineCount < 5;
  }
</script>

<div class="sidebar">
  <div class="nav-section games-section">
    <div class="nav-label">Games</div>
    <ul class="nav-list games-list">
      {#each games as game}
        <li class:selected={selectedGame === game}>
          <button class="game-select-btn" on:click={() => onGameSelect(game)}>
            <span class="game-name">{game.replace('.log', '')}</span>
            {#if canDeleteGame(game)}
              <button class="delete-btn" on:click={(e) => handleDeleteGame(game, e)} title="Delete game">✕</button>
            {/if}
          </button>
        </li>
      {/each}
    </ul>
  </div>

  <div class="nav-section create-game-section">
    <div class="nav-label">Create Game</div>
    <div class="create-game-form">
      <input
        type="text"
        bind:value={newGameSeed}
        on:keydown={handleSeedKeydown}
        placeholder="seed"
        class="seed-input"
      />
      <button
        class="create-btn"
        on:click={handleCreateGame}
        disabled={newGameSeed.trim() === ''}
        title="Create new game with this seed"
      >
        +
      </button>
    </div>
  </div>

  {#if gameDetails}
    <div class="nav-section lines-section">
      <div class="nav-label">
        Log Lines
        {#if unsavedLines.length > 0}
          <span class="unsaved-count">({unsavedLines.length} unsaved)</span>
        {/if}
        {#if supersededCount > 0}
          <button class="toggle-superseded" on:click={() => showSuperseded = !showSuperseded}>
            {showSuperseded ? '▼' : '▶'} {supersededCount} replaced
          </button>
        {/if}
      </div>
      <ul class="nav-list log-lines">
        {#each allLines as line, index}
          {@const superseded = isSuperseded(index)}
          {@const newBranch = isNewBranch(index)}
          {#if !superseded || showSuperseded}
            <li
              class:selected={selectedAllLinesIndex === index}
              class:unsaved={index >= savedLineCount}
              class:superseded={superseded}
              class:new-branch={newBranch}
              class:fork-point={forkPoint === index}
            >
              <button on:click={() => handleLineClick(index)}>
                {#if forkPoint === index}
                  <span class="branch-indicator">├─</span>
                {/if}
                <span class="line-num">L{getDisplayLineNumber(index)}</span>
                <span class="line-preview">{line}</span>
                {#if superseded}
                  <span class="superseded-marker">✕</span>
                {:else if newBranch}
                  <span class="unsaved-marker">★</span>
                {:else if index >= savedLineCount}
                  <span class="unsaved-marker">*</span>
                {/if}
              </button>
            </li>
          {/if}
        {/each}
      </ul>
      <div class="nav-controls">
        <button class="nav-btn nav-prev" on:click={goToPrevious} disabled={selectedLine === 0 || selectedLine === null} title="Previous line">
          ←
        </button>
        <button class="nav-btn nav-clear" on:click={handleClear} disabled={unsavedLines.length === 0} title="Clear unsaved lines">
          ×
        </button>
        <button class="nav-btn nav-save" on:click={handleSave} disabled={unsavedLines.length === 0} title="Save to current game">
          💾
        </button>
        <button class="nav-btn nav-fork" on:click={handleSaveAsNew} disabled={forkPoint === null || unsavedLines.length === 0} title="Save as new fork">
          ⎇
        </button>
        <button class="nav-btn nav-next" on:click={goToNext} disabled={selectedLine === null || selectedLine >= combinedLinesLength - 1} title="Next line">
          →
        </button>
      </div>
    </div>
  {/if}
</div>

<style>
  .sidebar {
    display: flex;
    flex-direction: column;
    border-right: 1px solid #222;
    overflow-y: auto;
  }

  .nav-section {
    border-bottom: 1px solid #222;
  }

  .games-section {
    max-height: 200px;
    display: flex;
    flex-direction: column;
    overflow: hidden;
  }

  .games-list {
    overflow-y: auto;
    flex: 1;
  }

  .lines-section {
    flex: 1;
    display: flex;
    flex-direction: column;
    overflow: hidden;
  }

  .nav-label {
    padding: 0.3rem 0.5rem;
    font-size: 0.7rem;
    color: #555;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    background: #0a0a0a;
  }

  .nav-list {
    list-style: none;
    padding: 0.15rem 0.35rem;
    margin: 0;
  }

  .nav-list li {
    margin: 0;
  }

  .game-select-btn {
    width: 100%;
    padding: 0.3rem 0.4rem;
    background: none;
    border: none;
    color: #666;
    cursor: pointer;
    text-align: left;
    font-size: 0.8rem;
    transition: color 0.15s;
    display: flex;
    gap: 0.4rem;
    align-items: center;
    justify-content: space-between;
  }

  .game-select-btn:hover {
    color: #aaa;
  }

  .nav-list li.selected .game-select-btn {
    color: #fff;
  }

  .game-name {
    flex: 1;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .delete-btn {
    flex-shrink: 0;
    padding: 0.1rem 0.3rem;
    background: none;
    border: 1px solid transparent;
    color: #d32f2f;
    cursor: pointer;
    font-size: 0.9rem;
    line-height: 1;
    border-radius: 2px;
    transition: all 0.15s;
    opacity: 0.6;
  }

  .delete-btn:hover {
    opacity: 1;
    background: rgba(211, 47, 47, 0.1);
    border-color: #d32f2f;
  }

  .log-lines button {
    width: 100%;
    padding: 0.3rem 0.4rem;
    background: none;
    border: none;
    color: #666;
    cursor: pointer;
    text-align: left;
    font-size: 0.8rem;
    transition: color 0.15s;
    display: flex;
    gap: 0.4rem;
    align-items: center;
  }

  .log-lines button:hover {
    color: #aaa;
  }

  .log-lines li.selected button {
    color: #fff;
  }

  .log-lines .line-num {
    color: #555;
    font-size: 0.75rem;
    min-width: 2rem;
  }

  .log-lines .line-preview {
    color: inherit;
    font-size: 0.8rem;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .log-lines {
    flex: 1;
    overflow-y: auto;
  }

  .log-lines li.selected .line-num {
    color: #4a90e2;
  }

  .log-lines li.unsaved button {
    font-style: italic;
  }

  .log-lines li.unsaved .line-preview {
    color: #ffd93d;
  }

  .log-lines li.superseded button {
    opacity: 0.5;
  }

  .log-lines li.superseded .line-preview {
    text-decoration: line-through;
    color: #555;
  }

  .log-lines li.new-branch .line-preview {
    color: #4ade80;
  }

  .log-lines li.fork-point {
    position: relative;
  }

  .branch-indicator {
    color: #888;
    font-size: 0.75rem;
    margin-right: 0.2rem;
  }

  .superseded-marker {
    color: #d32f2f;
    margin-left: auto;
    font-size: 0.9rem;
  }

  .unsaved-marker {
    color: #ff9800;
    margin-left: auto;
    font-size: 0.9rem;
    font-weight: bold;
  }

  .unsaved-count {
    color: #ffd93d;
    font-size: 0.65rem;
    font-style: italic;
    margin-left: 0.3rem;
  }

  .toggle-superseded {
    background: none;
    border: none;
    color: #d32f2f;
    font-size: 0.65rem;
    cursor: pointer;
    margin-left: 0.5rem;
    padding: 0.1rem 0.3rem;
    border-radius: 2px;
    transition: background 0.15s;
  }

  .toggle-superseded:hover {
    background: rgba(211, 47, 47, 0.1);
  }

  .nav-controls {
    display: flex;
    gap: 0.25rem;
    padding: 0.5rem;
    border-top: 1px solid #222;
    background: #0a0a0a;
  }

  .nav-btn {
    flex: 1;
    min-width: 0;
    padding: 0.5rem;
    background: #1a1a1a;
    border: 1px solid #333;
    color: #888;
    cursor: pointer;
    font-size: 1rem;
    font-family: system-ui, -apple-system, sans-serif;
    line-height: 1;
    transition: all 0.15s;
    border-radius: 2px;
    display: flex;
    align-items: center;
    justify-content: center;
  }

  .nav-btn:hover:not(:disabled) {
    background: #2a2a2a;
    color: #fff;
    border-color: #4a90e2;
  }

  .nav-btn:disabled {
    opacity: 0.3;
    cursor: not-allowed;
  }

  /* Navigation buttons - neutral blue theme */
  .nav-prev, .nav-next {
    color: #4a90e2;
  }

  .nav-prev:hover:not(:disabled), .nav-next:hover:not(:disabled) {
    border-color: #4a90e2;
    color: #6ab0ff;
  }

  /* Clear button - destructive red theme */
  .nav-clear {
    color: #ff6b6b;
    font-size: 1.2rem;
    font-weight: bold;
  }

  .nav-clear:hover:not(:disabled) {
    border-color: #ff6b6b;
    color: #ff8787;
    background: rgba(255, 107, 107, 0.1);
  }

  /* Save button - success green theme */
  .nav-save {
    font-size: 1.1rem;
  }

  .nav-save:hover:not(:disabled) {
    border-color: #4ade80;
    background: rgba(74, 222, 128, 0.1);
  }

  /* Fork button - warning amber theme */
  .nav-fork {
    color: #fbbf24;
    font-size: 1.2rem;
  }

  .nav-fork:hover:not(:disabled) {
    border-color: #fbbf24;
    color: #fcd34d;
    background: rgba(251, 191, 36, 0.1);
  }

  .create-game-section {
    flex-shrink: 0;
  }

  .create-game-form {
    display: flex;
    gap: 0.25rem;
    padding: 0.5rem;
  }

  .seed-input {
    flex: 1;
    padding: 0.4rem;
    background: #1a1a1a;
    border: 1px solid #333;
    color: #fff;
    font-size: 0.8rem;
    border-radius: 2px;
    outline: none;
    transition: border-color 0.15s;
  }

  .seed-input:focus {
    border-color: #4a90e2;
  }

  .seed-input::placeholder {
    color: #555;
  }

  .create-btn {
    padding: 0.4rem 0.8rem;
    background: #1a1a1a;
    border: 1px solid #333;
    color: #4ade80;
    cursor: pointer;
    font-size: 1.2rem;
    font-weight: bold;
    transition: all 0.15s;
    border-radius: 2px;
    line-height: 1;
  }

  .create-btn:hover:not(:disabled) {
    background: #2a2a2a;
    border-color: #4ade80;
  }

  .create-btn:disabled {
    opacity: 0.3;
    cursor: not-allowed;
  }
</style>
