import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// Dev: browser calls /api/* → proxied to FastAPI (strip /api prefix).
// Prod: set VITE_API_BASE at build time (e.g. https://your-host) or serve API under same origin + /api.
export default defineConfig({
  plugins: [vue()],
  server: {
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
    },
  },
})
