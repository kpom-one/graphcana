<script>
  export let message = 'Loading...';
</script>

<div class="loading">
  <img src="/loading.png" alt="Loading..." class="spinner" />
  <p>{message}</p>
</div>

<style>
  .loading {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    height: 100%;
    gap: 1rem;
  }

  .spinner {
    width: 48px;
    height: 48px;
    animation: spin 1s linear infinite;
  }

  @keyframes spin {
    from { transform: rotate(0deg); }
    to { transform: rotate(360deg); }
  }

  p {
    color: #666;
    font-size: 0.85rem;
  }
</style>
