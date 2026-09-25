import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// Vite = the tool that runs our dev server and bundles the app.
// The react() plugin lets us write JSX inside .jsx files.
export default defineConfig({
  plugins: [react()],
  server: { port: 3000 },
})
