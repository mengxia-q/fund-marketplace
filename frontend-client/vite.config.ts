/// <reference types="vitest/config" />
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import path from 'path'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
  server: {
    port: 3001,
    proxy: {
      '/api/v1/chat': {
        target: 'http://localhost:9999',
        changeOrigin: true,
      },
      '/api/v1': {
        target: 'http://localhost:9999',
        changeOrigin: true,
      },
      '/api/support': {
        target: 'http://localhost:9999',
        changeOrigin: true,
      },
      '/ws/support': {
        target: 'http://localhost:9999',
        changeOrigin: true,
        ws: true,
      },
      '/api': {
        target: 'http://localhost:9999',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, '')
      },
      '/public': {
        target: 'http://localhost:9999',
        changeOrigin: true,
      }
    }
  },
  test: {
    globals: true,
    environment: 'jsdom',
    setupFiles: './tests/setup.ts',
    coverage: {
      provider: 'v8',
      reporter: ['text', 'html'],
      exclude: ['node_modules/', 'tests/setup.ts']
    }
  }
})
