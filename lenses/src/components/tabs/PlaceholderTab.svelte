<script>
  export let message = 'Coming soon';
  export let hasGraph = false;
</script>

<div class="placeholder">
  {#if hasGraph}
    <p>{message}</p>
  {:else}
    <p>Select a line to load graph</p>
  {/if}
</div>

<style>
  .placeholder {
    display: flex;
    align-items: center;
    justify-content: center;
    height: 100%;
    color: #555;
    font-size: 0.9rem;
  }
</style>
