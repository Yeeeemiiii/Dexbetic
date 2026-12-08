import { defineConfig } from 'vite';
import { svelte } from '@sveltejs/vite-plugin-svelte';

export default defineConfig({
  plugins: [svelte()],
  base: '/static/',                                         // FastAPI serves the build under /static
  server: { proxy: { '/api': 'http://localhost:8000' } }, // dev: forward API to FastAPI
  build: { outDir: '../static', emptyOutDir: true }       // build output served by FastAPI
});
