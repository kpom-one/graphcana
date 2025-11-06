<script>
  import { onMount } from 'svelte';
  import { getDecks, getDeck } from '../lib/api.js';

  let decks = [];
  let loading = true;
  let error = null;
  let selectedDeck = null;
  let deckDetails = null;

  onMount(async () => {
    try {
      const data = await getDecks();
      decks = data.decks || [];
    } catch (err) {
      error = err.message;
    } finally {
      loading = false;
    }
  });

  async function handleLoadDeck(filename) {
    try {
      selectedDeck = filename;
      deckDetails = await getDeck(filename);
    } catch (err) {
      error = err.message;
    }
  }
</script>

<div class="decks-container">
  {#if loading}
    <p class="loading">Loading decks...</p>
  {:else if error}
    <p class="error">Error: {error}</p>
  {:else if decks.length === 0}
    <p class="empty">No decks found</p>
  {:else}
    <div class="decks-grid">
      <ul class="decks-list">
        {#each decks as deck}
          <li class:selected={selectedDeck === deck}>
            <button on:click={() => handleLoadDeck(deck)}>
              {deck.replace('.dek', '')}
            </button>
          </li>
        {/each}
      </ul>

      {#if deckDetails}
        <div class="detail-view">
          <div class="meta-bar">
            <span class="primary">{deckDetails.name}</span>
            <span class="separator">·</span>
            <span class="meta">{deckDetails.total} cards</span>
          </div>
          <div class="content-display">
            <div class="cards-grid">
              {#each deckDetails.cards as card}
                <div class="card-item">
                  <img
                    src="/card-image/{encodeURIComponent(card.name)}"
                    alt={card.name}
                    class="card-image"
                    title={card.name}
                  />
                  {#if card.count > 1}
                    <div class="count-badge">{card.count}×</div>
                  {/if}
                </div>
              {/each}
            </div>
          </div>
        </div>
      {:else}
        <div class="placeholder">Select a deck</div>
      {/if}
    </div>
  {/if}
</div>

<style>
  .decks-container {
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

  .decks-grid {
    display: grid;
    grid-template-columns: 140px 1fr;
    gap: 0;
    height: 100%;
  }

  .decks-list {
    list-style: none;
    padding: 0.25rem 0.5rem;
    margin: 0;
    overflow-y: auto;
    border-right: 1px solid #222;
  }

  .decks-list li {
    margin: 0;
  }

  .decks-list button {
    width: 100%;
    padding: 0.4rem 0.5rem;
    background: none;
    border: none;
    color: #666;
    cursor: pointer;
    text-align: left;
    font-size: 0.9rem;
    transition: color 0.15s;
  }

  .decks-list button:hover {
    color: #aaa;
  }

  .decks-list li.selected button {
    color: #fff;
  }

  .detail-view {
    display: flex;
    flex-direction: column;
    overflow: hidden;
  }

  .meta-bar {
    display: flex;
    gap: 0.5rem;
    align-items: center;
    padding: 0.5rem 0.75rem;
    border-bottom: 1px solid #222;
    font-size: 0.85rem;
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

  .content-display {
    flex: 1;
    overflow-y: auto;
    padding: 0.75rem;
  }

  .cards-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(120px, 1fr));
    gap: 0.75rem;
    padding: 0;
  }

  .card-item {
    position: relative;
    aspect-ratio: 0.717;
    border-radius: 6px;
    overflow: hidden;
    transition: transform 0.2s ease, box-shadow 0.2s ease;
  }

  .card-item:hover {
    transform: translateY(-4px);
    box-shadow: 0 8px 16px rgba(0, 0, 0, 0.6);
  }

  .card-image {
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
    border-radius: 6px;
  }

  .count-badge {
    position: absolute;
    top: 6px;
    left: 6px;
    background: rgba(0, 0, 0, 0.85);
    color: #fff;
    padding: 0.25rem 0.5rem;
    border-radius: 4px;
    font-size: 0.85rem;
    font-weight: 600;
    border: 1px solid rgba(255, 255, 255, 0.2);
    box-shadow: 0 2px 4px rgba(0, 0, 0, 0.5);
  }

  .placeholder {
    display: flex;
    align-items: center;
    justify-content: center;
    color: #444;
  }
</style>
