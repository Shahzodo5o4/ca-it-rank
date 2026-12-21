import { defineConfig } from 'vite'
import path from 'path'
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'

// GitHub Pages loyiha sahifasi uchun: https://<user>.github.io/ca-it-rank/
// Lokal ishlaganda base '/' bo'lib qoladi.
const base = process.env.GITHUB_ACTIONS ? '/ca-it-rank/' : '/'

export default defineConfig({
  base,
  plugins: [
    react(),
    tailwindcss(),
  ],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
  server: {
    port: 5173,
    host: true,
  },
  build: {
    outDir: 'dist',
    sourcemap: false,
  }
})
