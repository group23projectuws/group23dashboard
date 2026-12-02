import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// The API runs on :8010 (8000 is often taken); proxying /api avoids CORS during development.
// Override with G23_API=http://localhost:PORT
export default defineConfig({
  plugins: [vue()],
  server: { port: 5173, proxy: { '/api': process.env.G23_API || 'http://localhost:8010' } },
})
