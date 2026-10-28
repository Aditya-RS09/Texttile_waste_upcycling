import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// Vite = the tool that runs our dev server and bundles the app.
// The react() plugin lets us write JSX inside .jsx files.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,
    // the FastAPI backend runs on :8000 (uvicorn app.main:app --reload).
    // Proxying means the browser only ever talks to :3000, so no CORS in dev.
    proxy: {
      '/api': 'http://localhost:8000',
      '/uploads': 'http://localhost:8000',
    },
  },
})
