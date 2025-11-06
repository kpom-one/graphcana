<script>
  import { onMount } from 'svelte';
  import navaid from 'navaid';
  import Games from './lenses/Games.svelte';
  import Decks from './lenses/Decks.svelte';

  let currentComponent = Games;
  let router;

  onMount(() => {
    router = navaid('/', () => currentComponent = Games)
      .on('/lenses', () => currentComponent = Games)
      .on('/lenses/games', () => currentComponent = Games)
      .on('/lenses/games/:game', () => currentComponent = Games)
      .on('/lenses/games/:game/:tab', () => currentComponent = Games)
      .on('/lenses/decks', () => currentComponent = Decks)
      .listen();

    return () => router.unlisten();
  });

  function navigate(e, href) {
    e.preventDefault();
    router.route(href);
  }
</script>

<main>
  <nav>
    <h1>Graphcana</h1>
    <div class="nav-links">
      <a href="/lenses/games" on:click={(e) => navigate(e, '/lenses/games')}>Games</a>
      <span class="separator">|</span>
      <a href="/lenses/decks" on:click={(e) => navigate(e, '/lenses/decks')}>Decks</a>
    </div>
  </nav>

  <div class="content">
    <svelte:component this={currentComponent} />
  </div>
</main>

<style>
  :global(body) {
    margin: 0;
    padding: 0;
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    background: #1a1a1a;
    color: #e0e0e0;
  }

  main {
    display: flex;
    flex-direction: column;
    height: 100vh;
  }

  nav {
    background: #1a1a1a;
    padding: 0.4rem 0.75rem;
    border-bottom: 1px solid #222;
    display: flex;
    align-items: center;
    gap: 1rem;
  }

  h1 {
    margin: 0;
    font-size: 1rem;
    color: #fff;
    font-weight: 500;
  }

  .nav-links {
    display: flex;
    gap: 0.5rem;
    align-items: center;
    font-size: 0.85rem;
  }

  .nav-links a {
    color: #777;
    text-decoration: none;
    transition: color 0.15s;
  }

  .nav-links a:hover {
    color: #fff;
  }

  .nav-links .separator {
    color: #333;
  }

  .content {
    flex: 1;
    overflow: auto;
    padding: 0;
  }
</style>
