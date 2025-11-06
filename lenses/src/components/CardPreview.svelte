<script>
  export let card = null; // { nodeId, node, cardName }
</script>

{#if card && card.cardName}
  <div class="card-preview">
    <img
      src="/card-image/{encodeURIComponent(card.cardName)}"
      alt={card.cardName}
      class="card-image"
    />
    <div class="card-metadata">
      <div class="meta-item">
        <span class="meta-label">Node ID:</span>
        <span class="meta-value">{card.nodeId}</span>
      </div>
      {#if card.node.type}
        <div class="meta-item">
          <span class="meta-label">Type:</span>
          <span class="meta-value">{card.node.type}</span>
        </div>
      {/if}
      {#if card.node.owner}
        <div class="meta-item">
          <span class="meta-label">Owner:</span>
          <span class="meta-value">{card.node.owner}</span>
        </div>
      {/if}
      {#if card.node.zone}
        <div class="meta-item">
          <span class="meta-label">Zone:</span>
          <span class="meta-value">{card.node.zone}</span>
        </div>
      {/if}
      {#if card.node.exerted !== undefined}
        <div class="meta-item">
          <span class="meta-label">Exerted:</span>
          <span class="meta-value">{card.node.exerted ? 'Yes' : 'No'}</span>
        </div>
      {/if}
      {#if card.node.damage !== undefined}
        <div class="meta-item">
          <span class="meta-label">Damage:</span>
          <span class="meta-value">{card.node.damage}</span>
        </div>
      {/if}
      {#if card.node.willpower !== undefined}
        <div class="meta-item">
          <span class="meta-label">Willpower:</span>
          <span class="meta-value">{card.node.willpower}</span>
        </div>
      {/if}
    </div>
  </div>
{/if}

<style>
  .card-preview {
    position: fixed;
    bottom: 20px;
    left: 20px;
    background: rgba(0, 0, 0, 0.95);
    border: 2px solid #4a90e2;
    border-radius: 8px;
    padding: 16px;
    z-index: 10000;
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.8);
    max-width: 220px;
    pointer-events: none;
  }

  .card-image {
    width: 100%;
    border-radius: 8px;
    display: block;
    margin-bottom: 12px;
    image-rendering: crisp-edges;
    image-rendering: -webkit-optimize-contrast;
  }

  .card-metadata {
    display: flex;
    flex-direction: column;
    gap: 6px;
  }

  .meta-item {
    display: flex;
    justify-content: space-between;
    font-size: 0.85rem;
  }

  .meta-label {
    color: #888;
    font-weight: 500;
  }

  .meta-value {
    color: #e0e0e0;
    font-weight: 600;
  }
</style>
