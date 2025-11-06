import { defineConfig } from 'vite'
import { svelte } from '@sveltejs/vite-plugin-svelte'

export default defineConfig({
  plugins: [svelte()],
  server: {
    port: 5173,
    proxy: {
      '/games': 'http://localhost:8008',
      '/decks': 'http://localhost:8008',
      '/load-game': 'http://localhost:8008',
      '/save-game': 'http://localhost:8008',
      '/generate-graph': 'http://localhost:8008',
      '/generate-game-tree': 'http://localhost:8008',
      '/card-image': 'http://localhost:8008',
    }
  }
})
