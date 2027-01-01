import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// En desarrollo, el frontend y la API viven en el mismo origen (proxy).
// Así no hace falta CORS y la cookie de sesión funciona igual que en producción.
const URL_API = process.env.SEL_API_URL ?? 'http://127.0.0.1:8000'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    strictPort: true,
    proxy: {
      '/api': { target: URL_API, changeOrigin: false },
      '/media': { target: URL_API, changeOrigin: false },
    },
  },
})
