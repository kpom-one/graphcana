<script>
  import { onMount } from 'svelte';
  import { getGames, loadGame, generateGraph, saveGame, deleteGame } from '../lib/api.js';
  import Sidebar from '../components/Sidebar.svelte';
  import MetaBar from '../components/MetaBar.svelte';
  import TabBar from '../components/TabBar.svelte';
  import LoadingSpinner from '../components/LoadingSpinner.svelte';
  import OverviewTab from '../components/tabs/OverviewTab.svelte';
  import GraphTab from '../components/tabs/GraphTab.svelte';
  import PlayTab from '../components/tabs/PlayTab.svelte';
  import MetaTab from '../components/tabs/MetaTab.svelte';
  import DecisionTreeTab from '../components/tabs/DecisionTreeTab.svelte';
  import PlaceholderTab from '../components/tabs/PlaceholderTab.svelte';

  let games = [];
  let gameLineCounts = {}; // Map of gamename -> line count
  let loading = true;
  let error = null;
  let selectedGame = null;
  let gameDetails = null;
  let activeTab = 'overview';
  let selectedLine = null;
  let graphState = null;
  let graphLoading = false;
  let graphError = null;
  let unsavedLines = [];  // User-appended log lines (not persisted)
  let forkPoint = null;   // Line index where we forked from saved history

  // Combined log = saved lines + unsaved lines
  // If we've forked, only include saved lines up to the fork point
  $: combinedLines = gameDetails
    ? (forkPoint !== null
        ? [...gameDetails.lines.slice(0, forkPoint + 1), ...unsavedLines]
        : [...gameDetails.lines, ...unsavedLines])
    : [];

  const tabs = [
    { id: 'overview', label: 'Overview' },
    { id: 'graph', label: 'Graph' },
    { id: 'play', label: 'Play' },
    { id: 'tree', label: 'Tree' },
    { id: 'meta', label: 'Meta' },
  ];

  onMount(async () => {
    try {
      const data = await getGames();
      games = (data.games || []).sort();

      // Load line counts for all games
      await loadGameLineCounts();

      // Parse URL path for game and tab: /lenses/games/5-test/graph?line=20
      const path = window.location.pathname;
      const match = path.match(/^\/lenses\/games\/([^\/]+)(?:\/([^\/]+))?/);

      if (match) {
        const gameParam = match[1];
        const tabParam = match[2];

        // Parse line query param
        const urlParams = new URLSearchParams(window.location.search);
        const lineParam = urlParams.get('line');

        await handleLoadGame(gameParam + '.log', false);

        // Set tab: if URL has a tab, use it; otherwise keep current tab (defaults to 'overview' on first load)
        if (tabParam && tabs.find(t => t.id === tabParam)) {
          activeTab = tabParam;
        }
        // If no tabParam, keep the existing activeTab value (which starts as 'overview')

        // Set line (defaults to last line if not specified)
        if (gameDetails) {
          if (lineParam) {
            const lineNum = parseInt(lineParam, 10) - 1; // Convert to 0-indexed
            if (lineNum >= 0 && lineNum < gameDetails.lines.length) {
              selectedLine = lineNum;
            } else {
              selectedLine = gameDetails.lines.length - 1; // Default to last
            }
          } else {
            selectedLine = gameDetails.lines.length - 1; // Default to last
          }
          await loadGraphForLine(selectedLine);
        }
      }
    } catch (err) {
      error = err.message;
    } finally {
      loading = false;
    }
  });

  async function loadGameLineCounts() {
    const counts = {};
    for (const game of games) {
      try {
        const name = game.replace('.log', '');
        const details = await loadGame(name);
        counts[game] = details.lines ? details.lines.length : 0;
      } catch (err) {
        console.error(`Failed to load line count for ${game}:`, err);
        counts[game] = 0;
      }
    }
    gameLineCounts = counts;
  }

  async function handleLoadGame(gamename, updateUrl = true) {
    try {
      selectedGame = gamename;
      const name = gamename.replace('.log', '');
      gameDetails = await loadGame(name);
      unsavedLines = [];  // Clear unsaved lines when switching games
      forkPoint = null;   // Clear fork point when switching games

      // Clamp selectedLine to the new game's max line
      // If no line selected or it's beyond the new game's length, go to last line
      if (selectedLine === null || selectedLine >= gameDetails.lines.length) {
        selectedLine = gameDetails.lines.length - 1;
      }
      // Otherwise keep the same line number

      if (updateUrl) {
        updateURL(name, activeTab, selectedLine);
      }

      // Wait for reactive statements to update before loading graph
      await new Promise(resolve => setTimeout(resolve, 0));

      // Load graph when switching games (unless on tree tab)
      if (selectedLine !== null && activeTab !== 'tree') {
        await loadGraphForLine(selectedLine);
      }
    } catch (err) {
      console.error('Failed to load game:', err);
      error = err.message;
      gameDetails = null;
    }
  }

  async function loadGraphForLine(lineIndex) {
    if (!gameDetails || lineIndex === null) return;

    graphLoading = true;
    graphError = null;
    graphState = null;

    try {
      // Get lines up to and including the selected line
      // Uses combinedLines (saved + unsaved) so we can navigate to any line
      const linesToSend = combinedLines.slice(0, lineIndex + 1);

      const graph = await generateGraph(
        linesToSend,
        gameDetails.seed,
        gameDetails.decks
      );

      graphState = graph;
    } catch (err) {
      console.error('Failed to load graph:', err);
      graphError = err.message;
    } finally {
      graphLoading = false;
    }
  }

  async function handleLineSelect(lineIndex) {
    selectedLine = lineIndex;

    if (selectedGame) {
      const name = selectedGame.replace('.log', '');
      updateURL(name, activeTab, lineIndex);
    }

    // Only load graph state for tabs that need it (Tree tab doesn't use graphState)
    if (activeTab !== 'tree') {
      await loadGraphForLine(lineIndex);
    }
  }

  async function appendAndProgress(actionLine) {
    const savedLineCount = gameDetails?.lines?.length || 0;
    const effectiveLastSavedIndex = forkPoint !== null ? forkPoint : savedLineCount - 1;

    // Detect if this is a "plus edge" that should append to the last line
    const isPlusEdge = actionLine.startsWith('+ ');

    // Check if we're currently on a staged (unsaved) line
    const currentLineIsStagedStart = forkPoint !== null ? forkPoint + 1 : savedLineCount;
    const isOnStagedLine = selectedLine !== null && selectedLine >= currentLineIsStagedStart;

    // If we're editing a staged line, erase all unsaved lines after the current position
    if (isOnStagedLine && unsavedLines.length > 0) {
      const positionInUnsaved = selectedLine - currentLineIsStagedStart;
      // Keep only lines up to and including current position
      unsavedLines = unsavedLines.slice(0, positionInUnsaved + 1);
    }

    // Check if we're forking (clicking action when on a saved line that's not the last saved line)
    const isForking = selectedLine !== null && selectedLine < effectiveLastSavedIndex;

    if (isPlusEdge) {
      // Plus edge: append to the last line instead of creating a new line
      if (unsavedLines.length > 0) {
        // Append to the last unsaved line
        const lastIndex = unsavedLines.length - 1;
        unsavedLines = [
          ...unsavedLines.slice(0, lastIndex),
          unsavedLines[lastIndex] + ' ' + actionLine.substring(2) // Remove "+ " prefix
        ];
      } else if (forkPoint !== null) {
        // Create first unsaved line by appending to fork point line
        const forkLine = gameDetails.lines[forkPoint];
        unsavedLines = [forkLine + ' ' + actionLine.substring(2)];
      } else {
        // Create first unsaved line by appending to last saved line
        const lastSavedLine = gameDetails.lines[savedLineCount - 1] || '';
        unsavedLines = [lastSavedLine + ' ' + actionLine.substring(2)];
      }
    } else if (isForking) {
      // We're creating a new branch - mark the fork point and start fresh
      forkPoint = selectedLine;
      unsavedLines = [actionLine];
    } else {
      // Normal append: create a new line
      unsavedLines = [...unsavedLines, actionLine];
    }

    // Wait for next tick to ensure combinedLines has updated
    await new Promise(resolve => setTimeout(resolve, 0));

    // Progress to the new line (stay on same line for plus edges, move to next for new lines)
    let newLineIndex;
    if (isPlusEdge) {
      // Stay on the same line after appending
      newLineIndex = selectedLine;
    } else {
      // Move to the newly created line
      newLineIndex = (forkPoint !== null ? forkPoint : (gameDetails?.lines?.length || 0) - 1) + unsavedLines.length;
    }
    selectedLine = newLineIndex;

    // Update URL
    if (selectedGame) {
      const name = selectedGame.replace('.log', '');
      updateURL(name, activeTab, newLineIndex);
    }

    // Load graph for new line (only if not on tree tab)
    if (activeTab !== 'tree') {
      await loadGraphForLine(newLineIndex);
    }
  }

  async function clearUnsaved() {
    // Clear unsaved lines and fork point
    unsavedLines = [];
    forkPoint = null;

    // If current selection is in unsaved range, go back to last saved line
    if (gameDetails && selectedLine >= gameDetails.lines.length) {
      const lastSavedLine = gameDetails.lines.length - 1;
      selectedLine = lastSavedLine;

      if (selectedGame) {
        const name = selectedGame.replace('.log', '');
        updateURL(name, activeTab, lastSavedLine);
      }

      if (activeTab !== 'tree') {
        await loadGraphForLine(lastSavedLine);
      }
    }
  }

  async function saveUnsaved() {
    if (!gameDetails || unsavedLines.length === 0) {
      return;
    }

    try {
      // Combine saved + unsaved lines for saving
      // If we forked, only save lines up to fork point + new branch
      let allLinesToSave;
      if (forkPoint !== null) {
        // Fork case: save lines [0...forkPoint] + unsavedLines
        const linesToKeep = gameDetails.lines.slice(0, forkPoint + 1);
        allLinesToSave = [...linesToKeep, ...unsavedLines];
      } else {
        // Normal case: save all existing lines + unsaved
        allLinesToSave = [...gameDetails.lines, ...unsavedLines];
      }

      const previousSavedCount = gameDetails.lines.length;
      const unsavedCount = unsavedLines.length;

      // Save to the same game name
      const gamename = selectedGame.replace('.log', '');

      console.log('Saving game:', {
        gamename,
        previousSavedCount,
        unsavedCount,
        forkPoint,
        totalLines: allLinesToSave.length
      });

      const result = await saveGame({
        gamename,
        lines: allLinesToSave,
        seed: gameDetails.seed,
        decks: gameDetails.decks
      });

      console.log('Save result:', result);

      if (result.error) {
        console.error('Save failed:', result.error);
        alert(`Failed to save: ${result.error}`);
        return;
      }

      if (result.success) {
        // Reload the game to get the updated saved state
        await handleLoadGame(selectedGame, false);

        console.log('After reload:', {
          newSavedCount: gameDetails.lines.length,
          expectedCount: allLinesToSave.length
        });

        // Verify the save worked
        if (gameDetails.lines.length === allLinesToSave.length) {
          console.log('✅ Save successful - all lines now saved');
        } else {
          console.error('❌ Save may have failed - line count mismatch');
        }

        // Stay on the same line we were viewing
        if (selectedLine !== null && activeTab !== 'tree') {
          await loadGraphForLine(selectedLine);
        }
      } else {
        console.error('Save returned success=false');
        alert('Failed to save: Unknown error');
      }
    } catch (err) {
      console.error('Save error:', err);
      alert(`Failed to save: ${err.message}`);
    }
  }

  async function saveAsNew() {
    if (!gameDetails || unsavedLines.length === 0 || forkPoint === null) {
      return;
    }

    try {
      // Build the forked lines (lines up to fork point + new branch)
      const linesToKeep = gameDetails.lines.slice(0, forkPoint + 1);
      const allLinesToSave = [...linesToKeep, ...unsavedLines];

      // Calculate the first new line number (1-indexed)
      const firstNewLineNumber = forkPoint + 2;

      // Create the new game name
      const currentGameName = selectedGame.replace('.log', '');
      const newGameName = `${currentGameName}.${firstNewLineNumber}.fork`;

      console.log('Saving as new fork:', {
        currentGameName,
        newGameName,
        forkPoint,
        firstNewLineNumber,
        totalLines: allLinesToSave.length
      });

      const result = await saveGame({
        gamename: newGameName,
        lines: allLinesToSave,
        seed: gameDetails.seed,
        decks: gameDetails.decks
      });

      console.log('Save as new result:', result);

      if (result.error) {
        console.error('Save as new failed:', result.error);
        alert(`Failed to save fork: ${result.error}`);
        return;
      }

      if (result.success) {
        // Reload games list to include the new fork
        const data = await getGames();
        games = (data.games || []).sort();
        await loadGameLineCounts();

        // Load the new game
        await handleLoadGame(`${newGameName}.log`, true);

        console.log('✅ Fork saved successfully as:', newGameName);
      } else {
        console.error('Save returned success=false');
        alert('Failed to save fork: Unknown error');
      }
    } catch (err) {
      console.error('Save as new error:', err);
      alert(`Failed to save fork: ${err.message}`);
    }
  }

  function handleTabChange(tabId) {
    activeTab = tabId;
    if (selectedGame) {
      const name = selectedGame.replace('.log', '');
      updateURL(name, tabId, selectedLine);
    }
  }

  function updateURL(game, tab, lineIndex) {
    let url = `/lenses/games/${game}/${tab}`;
    if (lineIndex !== null) {
      // Add 1 to convert from 0-indexed to 1-indexed for URL
      url += `?line=${lineIndex + 1}`;
    }
    window.history.pushState({}, '', url);
  }

  async function handleCreateGame(seed) {
    try {
      // Use seed as the game name
      const gamename = seed;

      // Default decks (hardcoded for now)
      const defaultDecks = {
        p1: 'blurple',
        p2: 'yellow-steel'
      };

      // Create game with s:t1 as first line
      const initialLines = ['s:t1'];

      // Save the new game
      const result = await saveGame({
        gamename,
        lines: initialLines,
        seed: seed,
        decks: defaultDecks
      });

      if (result.error) {
        alert(`Failed to create game: ${result.error}`);
        return;
      }

      // Reload games list
      const data = await getGames();
      games = (data.games || []).sort();
      await loadGameLineCounts();

      // Load the newly created game
      await handleLoadGame(gamename + '.log', true);
    } catch (err) {
      console.error('Error creating game:', err);
      alert(`Failed to create game: ${err.message}`);
    }
  }

  async function handleDeleteGame(gamename) {
    try {
      const name = gamename.replace('.log', '');
      const result = await deleteGame(name);

      if (result.error) {
        alert(`Failed to delete game: ${result.error}`);
        return;
      }

      // Reload games list
      const data = await getGames();
      games = (data.games || []).sort();
      await loadGameLineCounts();

      // If we just deleted the selected game, clear selection
      if (selectedGame === gamename) {
        selectedGame = null;
        gameDetails = null;
        selectedLine = null;
        graphState = null;
        unsavedLines = [];
        forkPoint = null;
      }
    } catch (err) {
      console.error('Error deleting game:', err);
      alert(`Failed to delete game: ${err.message}`);
    }
  }
</script>

<div class="games-container">
  {#if loading}
    <p class="loading">Loading games...</p>
  {:else if error}
    <p class="error">Error: {error}</p>
  {:else}
    <div class="games-grid">
      <Sidebar
        {games}
        {gameLineCounts}
        {selectedGame}
        {gameDetails}
        {selectedLine}
        {unsavedLines}
        {forkPoint}
        onGameSelect={handleLoadGame}
        onLineSelect={handleLineSelect}
        onClearUnsaved={clearUnsaved}
        onSaveUnsaved={saveUnsaved}
        onSaveAsNew={saveAsNew}
        onCreateGame={handleCreateGame}
        onDeleteGame={handleDeleteGame}
      />

      {#if gameDetails}
        <div class="detail-view">
          <MetaBar {gameDetails} {selectedLine} />
          <TabBar {tabs} {activeTab} onTabChange={handleTabChange} />

          <div class="tab-content" class:with-padding={activeTab !== 'graph' && activeTab !== 'play'}>
            {#if graphLoading}
              <LoadingSpinner message="Loading graph state..." />
            {:else if graphError}
              <div class="error-message">Error loading graph: {graphError}</div>
            {:else if activeTab === 'overview'}
              <OverviewTab {gameDetails} {selectedLine} {graphState} />
            {:else if activeTab === 'graph'}
              {#if graphState}
                <GraphTab {graphState} />
              {:else}
                <PlaceholderTab message="Select a line to load graph" hasGraph={false} />
              {/if}
            {:else if activeTab === 'play'}
              {#if graphState}
                <PlayTab
                  {graphState}
                  onActionClick={appendAndProgress}
                  nextLine={selectedLine !== null && selectedLine < combinedLines.length - 1 ? combinedLines[selectedLine + 1] : null}
                  onNavigateNext={() => selectedLine < combinedLines.length - 1 && handleLineSelect(selectedLine + 1)}
                />
              {:else}
                <PlaceholderTab message="Select a line to load game state" hasGraph={false} />
              {/if}
            {:else if activeTab === 'tree'}
              {#if gameDetails}
                <DecisionTreeTab {gameDetails} {selectedLine} />
              {:else}
                <PlaceholderTab message="Load a game to view decision tree" hasGraph={false} />
              {/if}
            {:else if activeTab === 'meta'}
              {#if gameDetails && selectedLine !== null}
                <MetaTab {graphState} {gameDetails} {selectedLine} />
              {:else}
                <PlaceholderTab message="Select a line to load meta graph" hasGraph={false} />
              {/if}
            {/if}
          </div>
        </div>
      {:else}
        <div class="placeholder">Select a game</div>
      {/if}
    </div>
  {/if}
</div>

<style>
  .games-container {
    width: 100%;
    height: 100%;
  }

  .loading, .error, .empty {
    padding: 1rem;
    color: #666;
  }

  .error {
    color: #d32f2f;
  }

  .games-grid {
    display: grid;
    grid-template-columns: 280px 1fr;
    gap: 0;
    height: 100%;
  }

  .detail-view {
    display: flex;
    flex-direction: column;
    overflow: hidden;
  }

  .tab-content {
    flex: 1;
    overflow: hidden;
    padding: 0;
  }

  .tab-content.with-padding {
    padding: 0.75rem;
    overflow: auto;
  }

  .error-message {
    display: flex;
    align-items: center;
    justify-content: center;
    height: 100%;
    color: #d32f2f;
    font-size: 0.9rem;
  }

  .placeholder {
    display: flex;
    align-items: center;
    justify-content: center;
    color: #444;
  }
</style>
