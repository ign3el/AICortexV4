import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

// https://vite.dev/config/
export default defineConfig({
  base: './',
  server: {
    host: true,
    port: 8888,
    proxy: {
      '/vscode': {
        target: 'http://127.0.0.1:8080',
        changeOrigin: true,
        secure: false,
        ws: true
      },
      '/stable': {
        target: 'http://127.0.0.1:8080',
        changeOrigin: true,
        secure: false
      },
      '/sovereign/forge': {
        target: 'http://127.0.0.1:8080',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/sovereign\/forge/, '')
      }
    }
  },
  plugins: [
    react(),
    tailwindcss(),
  ],
  define: {
    '__BUILD_TIME__': JSON.stringify(new Date().toLocaleString())
  },
  build: {
    chunkSizeWarningLimit: 2000
  }
})
