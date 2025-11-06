<script>
  import CardPreview from '../CardPreview.svelte';
  import ActionSelector from '../ActionSelector.svelte';

  export let graphState;
  export let onActionClick = null;
  export let nextLine = null;
  export let onNavigateNext = null;

  let hoveredCard = null;

  $: p1 = graphState?.nodes?.p1 || {};
  $: p2 = graphState?.nodes?.p2 || {};

  // Get cards in each zone
  function getCardsInZone(player, zone) {
    if (!graphState?.nodes) return [];
    return Object.entries(graphState.nodes)
      .filter(([id, node]) =>
        node.type === 'card_in_zone' &&
        node.owner === player &&
        node.zone === zone
      )
      .map(([id, node]) => ({ id, ...node }));
  }

  function getCardsInPlay(player) {
    if (!graphState?.nodes) return [];
    return Object.entries(graphState.nodes)
      .filter(([id, node]) =>
        (node.type === 'character' || node.type === 'item') &&
        node.owner === player
      )
      .map(([id, node]) => ({ id, ...node }));
  }

  function getZoneCount(player, zone) {
    const zoneNode = graphState?.nodes?.[`${player}-${zone}`];
    // For visible zones (hand, discard), count actual card nodes
    // For hidden zones (deck, inkwell), use card_count property
    if (zone === 'hand' || zone === 'discard') {
      return getCardsInZone(player, zone).length;
    }
    return zoneNode?.card_count || 0;
  }

  function getTopDiscardCard(player) {
    const discardCards = getCardsInZone(player, 'discard');
    // Return the last card in discard (most recently discarded)
    return discardCards.length > 0 ? discardCards[discardCards.length - 1] : null;
  }

  function handleCardHover(card) {
    if (card.card_name) {
      hoveredCard = {
        nodeId: card.id,
        node: card,
        cardName: card.card_name
      };
    }
  }

  function handleCardLeave() {
    hoveredCard = null;
  }

  $: p1Hand = getCardsInZone('p1', 'hand');
  $: p1Play = getCardsInPlay('p1');
  $: p2Hand = getCardsInZone('p2', 'hand');
  $: p2Play = getCardsInPlay('p2');
</script>

<div class="play-tab">
  <div class="game-board">
    <!-- Opponent Area (P2) -->
    <div class="player-area opponent">
      <div class="player-info">
        <span>Opponent (P2)</span>
        <span class="lore">Lore: {p2.lore || 0}/20</span>
      </div>

      <div class="zones-row">
        <div class="zone fixed-width">
          <div class="zone-label">Deck</div>
          <div class="zone-counter">
            <img src="/back.png" alt="Card back" class="zone-back" />
            <div class="count">{getZoneCount('p2', 'deck')}</div>
          </div>
        </div>

        <div class="zone flex-zone">
          <div class="zone-label">Hand</div>
          <div class="cards">
            {#each p2Hand as card (card.id)}
              <div
                class="card"
                on:mouseenter={() => handleCardHover(card)}
                on:mouseleave={handleCardLeave}
              >
                <img
                  src="/card-image/{encodeURIComponent(card.card_name)}"
                  alt={card.card_name}
                  class="card-image"
                />
              </div>
            {/each}
          </div>
        </div>

        <div class="zone fixed-width">
          <div class="zone-label">Inkwell</div>
          <div class="zone-counter">
            <img src="/back.png" alt="Card back" class="zone-back" />
            <div class="count">{getZoneCount('p2', 'inkwell')}</div>
          </div>
        </div>

        <div class="zone fixed-width">
          <div class="zone-label">Discard</div>
          <div class="zone-counter discard">
            {#if getTopDiscardCard('p2')}
              <img
                src="/card-image/{encodeURIComponent(getTopDiscardCard('p2').card_name)}"
                alt="Top discard"
                class="zone-back"
              />
            {/if}
            <div class="count">{getZoneCount('p2', 'discard')}</div>
          </div>
        </div>
      </div>

      <div class="zone">
        <div class="zone-label">In Play</div>
        <div class="cards">
          {#each p2Play as card (card.id)}
            <div
              class="card"
              class:exerted={card.exerted}
              on:mouseenter={() => handleCardHover(card)}
              on:mouseleave={handleCardLeave}
            >
              <img
                src="/card-image/{encodeURIComponent(card.card_name)}"
                alt={card.card_name}
                class="card-image"
              />
              {#if card.damage}
                <div class="card-damage">{card.damage}</div>
              {/if}
            </div>
          {/each}
        </div>
      </div>
    </div>

    <!-- Action Selector (between players) -->
    <ActionSelector
      {graphState}
      {nextLine}
      {onNavigateNext}
      on:actionClick={(e) => onActionClick?.(e.detail.actionLine)}
    />

    <!-- Your Area (P1) -->
    <div class="player-area you">
      <div class="player-info">
        <span>You (P1)</span>
        <span class="lore">Lore: {p1.lore || 0}/20</span>
      </div>

      <div class="zone">
        <div class="zone-label">In Play</div>
        <div class="cards">
          {#each p1Play as card (card.id)}
            <div
              class="card"
              class:exerted={card.exerted}
              on:mouseenter={() => handleCardHover(card)}
              on:mouseleave={handleCardLeave}
            >
              <img
                src="/card-image/{encodeURIComponent(card.card_name)}"
                alt={card.card_name}
                class="card-image"
              />
              {#if card.damage}
                <div class="card-damage">{card.damage}</div>
              {/if}
            </div>
          {/each}
        </div>
      </div>

      <div class="zones-row">
        <div class="zone fixed-width">
          <div class="zone-label">Deck</div>
          <div class="zone-counter">
            <img src="/back.png" alt="Card back" class="zone-back" />
            <div class="count">{getZoneCount('p1', 'deck')}</div>
          </div>
        </div>

        <div class="zone flex-zone">
          <div class="zone-label">Hand</div>
          <div class="cards">
            {#each p1Hand as card (card.id)}
              <div
                class="card"
                on:mouseenter={() => handleCardHover(card)}
                on:mouseleave={handleCardLeave}
              >
                <img
                  src="/card-image/{encodeURIComponent(card.card_name)}"
                  alt={card.card_name}
                  class="card-image"
                />
              </div>
            {/each}
          </div>
        </div>

        <div class="zone fixed-width">
          <div class="zone-label">Inkwell</div>
          <div class="zone-counter">
            <img src="/back.png" alt="Card back" class="zone-back" />
            <div class="count">{getZoneCount('p1', 'inkwell')}</div>
          </div>
        </div>

        <div class="zone fixed-width">
          <div class="zone-label">Discard</div>
          <div class="zone-counter discard">
            {#if getTopDiscardCard('p1')}
              <img
                src="/card-image/{encodeURIComponent(getTopDiscardCard('p1').card_name)}"
                alt="Top discard"
                class="zone-back"
              />
            {/if}
            <div class="count">{getZoneCount('p1', 'discard')}</div>
          </div>
        </div>
      </div>
    </div>
  </div>
  <CardPreview card={hoveredCard} />
</div>

<style>
  .play-tab {
    width: 100%;
    height: 100%;
    overflow: auto;
    background: #0a0a0a;
    display: flex;
    flex-direction: column;
  }

  .game-board {
    display: flex;
    flex-direction: column;
    gap: 8px;
    flex: 1;
    padding: 10px;
    min-height: 0;
  }

  .player-area {
    background: #1a1a1a;
    border-radius: 8px;
    padding: 12px;
    border: 2px solid #333;
    height: 300px;
    display: flex;
    flex-direction: column;
    overflow: hidden;
  }

  .player-area.opponent {
    border-color: #d32f2f;
  }

  .player-area.you {
    border-color: #4a90e2;
  }

  .player-info {
    display: flex;
    justify-content: space-between;
    margin-bottom: 8px;
    font-size: 16px;
    font-weight: bold;
    color: #e0e0e0;
    flex-shrink: 0;
  }

  .lore {
    color: #ffd93d;
  }

  .zones-row {
    display: flex;
    gap: 10px;
    align-items: flex-start;
    margin-bottom: 10px;
    flex-shrink: 0;
  }

  .zone {
    margin-bottom: 10px;
    flex-shrink: 0;
  }

  .zone.fixed-width {
    flex: 0 0 auto;
  }

  .zone.flex-zone {
    flex: 1;
    min-width: 0;
  }

  .zone-label {
    font-size: 12px;
    color: #888;
    margin-bottom: 8px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    flex-shrink: 0;
  }

  .cards {
    display: flex;
    gap: 6px;
    flex-wrap: nowrap;
    height: 88px;
    overflow-x: auto;
    overflow-y: hidden;
    padding: 2px;
    flex-shrink: 0;
  }

  .card {
    position: relative;
    width: 60px;
    height: 84px;
    background: #222;
    border: 2px solid #555;
    border-radius: 4px;
    cursor: pointer;
    transition: all 0.2s;
    overflow: hidden;
    flex-shrink: 0;
  }

  .card:hover {
    transform: translateY(-8px);
    border-color: #4a90e2;
    box-shadow: 0 8px 16px rgba(74, 144, 226, 0.5);
    z-index: 10;
  }

  .card-image {
    width: 100%;
    height: 100%;
    object-fit: cover;
  }

  .card.exerted {
    opacity: 0.5;
    filter: grayscale(50%);
    transform: rotate(90deg);
  }

  .card.exerted:hover {
    transform: rotate(90deg) translateY(-8px);
  }

  .card-damage {
    position: absolute;
    top: 5px;
    right: 5px;
    background: #d32f2f;
    color: white;
    border-radius: 50%;
    width: 24px;
    height: 24px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 12px;
    font-weight: bold;
    box-shadow: 0 2px 4px rgba(0, 0, 0, 0.5);
  }

  .zone-counter {
    position: relative;
    width: 60px;
    height: 84px;
    background: #222;
    border: 2px solid #555;
    border-radius: 4px;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
  }

  .zone-counter .count {
    font-size: 28px;
    font-weight: bold;
    color: #e0e0e0;
    text-shadow:
      -1px -1px 0 #000,
      1px -1px 0 #000,
      -1px 1px 0 #000,
      1px 1px 0 #000;
    position: relative;
    z-index: 2;
  }

  .zone-back {
    position: absolute;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    object-fit: cover;
    border-radius: 4px;
    z-index: 1;
    filter: grayscale(70%);
    opacity: 0.4;
  }

  .zone-counter.discard .zone-back {
    filter: grayscale(50%);
    opacity: 0.7;
  }
</style>
