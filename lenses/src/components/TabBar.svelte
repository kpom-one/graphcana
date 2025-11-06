<script>
  export let tabs = [];
  export let activeTab;
  export let onTabChange;
</script>

<div class="tab-bar">
  {#each tabs as tab}
    <button
      class="tab"
      class:active={activeTab === tab.id}
      on:click={() => onTabChange(tab.id)}
    >
      {tab.label}
    </button>
  {/each}
</div>

<style>
  .tab-bar {
    display: flex;
    gap: 0;
    border-bottom: 1px solid #222;
  }

  .tab {
    padding: 0.4rem 0.75rem;
    background: none;
    border: none;
    color: #666;
    cursor: pointer;
    font-size: 0.8rem;
    border-bottom: 2px solid transparent;
    transition: all 0.15s;
  }

  .tab:hover {
    color: #aaa;
  }

  .tab.active {
    color: #fff;
    border-bottom-color: #4a90e2;
  }
</style>
