// vite.config.js
import { defineConfig } from "file:///Users/kaleb/workspace/random/graphcana/lenses/node_modules/vite/dist/node/index.js";
import { svelte } from "file:///Users/kaleb/workspace/random/graphcana/lenses/node_modules/@sveltejs/vite-plugin-svelte/src/index.js";
var vite_config_default = defineConfig({
  plugins: [svelte()],
  server: {
    port: 5173,
    proxy: {
      "/games": "http://localhost:8008",
      "/decks": "http://localhost:8008",
      "/load-game": "http://localhost:8008",
      "/save-game": "http://localhost:8008",
      "/generate-graph": "http://localhost:8008",
      "/card-image": "http://localhost:8008"
    }
  }
});
export {
  vite_config_default as default
};
//# sourceMappingURL=data:application/json;base64,ewogICJ2ZXJzaW9uIjogMywKICAic291cmNlcyI6IFsidml0ZS5jb25maWcuanMiXSwKICAic291cmNlc0NvbnRlbnQiOiBbImNvbnN0IF9fdml0ZV9pbmplY3RlZF9vcmlnaW5hbF9kaXJuYW1lID0gXCIvVXNlcnMva2FsZWIvd29ya3NwYWNlL3JhbmRvbS9ncmFwaGNhbmEvbGVuc2VzXCI7Y29uc3QgX192aXRlX2luamVjdGVkX29yaWdpbmFsX2ZpbGVuYW1lID0gXCIvVXNlcnMva2FsZWIvd29ya3NwYWNlL3JhbmRvbS9ncmFwaGNhbmEvbGVuc2VzL3ZpdGUuY29uZmlnLmpzXCI7Y29uc3QgX192aXRlX2luamVjdGVkX29yaWdpbmFsX2ltcG9ydF9tZXRhX3VybCA9IFwiZmlsZTovLy9Vc2Vycy9rYWxlYi93b3Jrc3BhY2UvcmFuZG9tL2dyYXBoY2FuYS9sZW5zZXMvdml0ZS5jb25maWcuanNcIjtpbXBvcnQgeyBkZWZpbmVDb25maWcgfSBmcm9tICd2aXRlJ1xuaW1wb3J0IHsgc3ZlbHRlIH0gZnJvbSAnQHN2ZWx0ZWpzL3ZpdGUtcGx1Z2luLXN2ZWx0ZSdcblxuZXhwb3J0IGRlZmF1bHQgZGVmaW5lQ29uZmlnKHtcbiAgcGx1Z2luczogW3N2ZWx0ZSgpXSxcbiAgc2VydmVyOiB7XG4gICAgcG9ydDogNTE3MyxcbiAgICBwcm94eToge1xuICAgICAgJy9nYW1lcyc6ICdodHRwOi8vbG9jYWxob3N0OjgwMDgnLFxuICAgICAgJy9kZWNrcyc6ICdodHRwOi8vbG9jYWxob3N0OjgwMDgnLFxuICAgICAgJy9sb2FkLWdhbWUnOiAnaHR0cDovL2xvY2FsaG9zdDo4MDA4JyxcbiAgICAgICcvc2F2ZS1nYW1lJzogJ2h0dHA6Ly9sb2NhbGhvc3Q6ODAwOCcsXG4gICAgICAnL2dlbmVyYXRlLWdyYXBoJzogJ2h0dHA6Ly9sb2NhbGhvc3Q6ODAwOCcsXG4gICAgICAnL2NhcmQtaW1hZ2UnOiAnaHR0cDovL2xvY2FsaG9zdDo4MDA4JyxcbiAgICB9XG4gIH1cbn0pXG4iXSwKICAibWFwcGluZ3MiOiAiO0FBQTRULFNBQVMsb0JBQW9CO0FBQ3pWLFNBQVMsY0FBYztBQUV2QixJQUFPLHNCQUFRLGFBQWE7QUFBQSxFQUMxQixTQUFTLENBQUMsT0FBTyxDQUFDO0FBQUEsRUFDbEIsUUFBUTtBQUFBLElBQ04sTUFBTTtBQUFBLElBQ04sT0FBTztBQUFBLE1BQ0wsVUFBVTtBQUFBLE1BQ1YsVUFBVTtBQUFBLE1BQ1YsY0FBYztBQUFBLE1BQ2QsY0FBYztBQUFBLE1BQ2QsbUJBQW1CO0FBQUEsTUFDbkIsZUFBZTtBQUFBLElBQ2pCO0FBQUEsRUFDRjtBQUNGLENBQUM7IiwKICAibmFtZXMiOiBbXQp9Cg==
