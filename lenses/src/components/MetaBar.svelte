<script>
  export let gameDetails;
  export let selectedLine = null;
</script>

<div class="meta-bar">
  <span class="primary">{gameDetails.gamename}</span>
  <span class="separator">·</span>
  <span class="meta">seed {gameDetails.seed}</span>
  <span class="separator">·</span>
  {#each Object.entries(gameDetails.decks) as [player, deck]}
    <span class="meta">{player} {deck}</span>
    <span class="separator">·</span>
  {/each}
  <span class="meta">{gameDetails.lines.length} lines</span>
  {#if selectedLine !== null}
    <span class="separator">·</span>
    <span class="meta highlight">@ L{selectedLine + 1}</span>
  {/if}
</div>

<style>
  .meta-bar {
    display: flex;
    gap: 0.5rem;
    align-items: center;
    padding: 0.4rem 0.75rem;
    border-bottom: 1px solid #222;
    font-size: 0.8rem;
  }

  .meta-bar .primary {
    color: #fff;
    font-weight: 500;
  }

  .meta-bar .separator {
    color: #444;
  }

  .meta-bar .meta {
    color: #777;
  }

  .meta-bar .meta.highlight {
    color: #4a90e2;
    font-weight: 500;
  }
</style>
