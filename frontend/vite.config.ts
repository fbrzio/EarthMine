import { realpathSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';

const root = fileURLToPath(new URL('.', import.meta.url));

/**
 * node_modules is a link to a folder outside the repo (see scripts/install-deps.mjs).
 * The dev server only serves files from folders it is told about, so add the real location.
 */
function realNodeModules(): string[] {
  try {
    return [realpathSync(fileURLToPath(new URL('./node_modules', import.meta.url)))];
  } catch {
    return [];
  }
}

// The API the dev server forwards /api to. Set EARTHMINE_API to point at another address.
const apiTarget = process.env.EARTHMINE_API || 'http://127.0.0.1:8000';

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    strictPort: true,
    proxy: {
      '/api': { target: apiTarget, changeOrigin: true },
      '/regions': { target: apiTarget, changeOrigin: true },
    },
    fs: { allow: [root, ...realNodeModules()] },
  },
  build: {
    outDir: 'dist',
    emptyOutDir: true,
    // MapLibre GL is about 1 MB minified on its own, so the default 500 kB warning is not useful here.
    chunkSizeWarningLimit: 1500,
  },
});
