/// <reference types="vitest/config" />
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { resolve } from 'path'

// Dev server proxies the same paths nginx serves in production.
const target = process.env.GATEWAY || 'http://localhost:9999'

export default defineConfig({
  plugins: [react()],
  resolve: { alias: { '@': resolve(__dirname, 'src') } },
  server: {
    host: '0.0.0.0',
    port: 3000,
    proxy: {
      '/api/v1': { target, changeOrigin: true },
      '/api/support': { target, changeOrigin: true },
      '/api': { target, changeOrigin: true, rewrite: (p) => p.replace(/^\/api/, '') },
    },
  },
  build: {
    outDir: 'dist',
    sourcemap: false,
    chunkSizeWarningLimit: 1500,
    rollupOptions: { output: { manualChunks: { vendor: ['react', 'react-dom', 'react-router-dom'], charts: ['echarts', 'echarts-for-react'], ui: ['antd'] } } },
  },
  test: { globals: true, environment: 'jsdom', setupFiles: './tests/setup.js' },
})
