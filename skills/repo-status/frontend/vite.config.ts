import { defineConfig } from 'vite';
import { svelte } from '@sveltejs/vite-plugin-svelte';
import tailwindcss from '@tailwindcss/vite';
import { viteSingleFile } from 'vite-plugin-singlefile';

// One self-contained file: all JS, CSS and the embedded font are inlined, so the
// report opens through file:// with no server and no network.
export default defineConfig({
  plugins: [tailwindcss(), svelte(), viteSingleFile()],
  build: { target: 'es2022', outDir: '../templates', emptyOutDir: true },
});
