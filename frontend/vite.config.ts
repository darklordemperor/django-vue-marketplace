import { fileURLToPath, URL } from 'node:url'
import { Agent } from 'node:http'
import tailwindcss from '@tailwindcss/vite'
import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vitest/config'

// Override when port 8000 is taken, e.g. DEV_API_TARGET=http://127.0.0.1:8010 npm run dev
const apiTarget = process.env.DEV_API_TARGET ?? 'http://127.0.0.1:8000'

export default defineConfig({
  envDir: '..',
  plugins: [vue(), tailwindcss()],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: apiTarget,
        changeOrigin: true,
        // Django's development server lets only 10 connections wait, and Windows refuses the
        // rest. More requests than this wait here instead.
        agent: new Agent({ maxSockets: 8 }),
      },
      '/media': {
        target: apiTarget,
        changeOrigin: true,
      },
      '/health': {
        target: apiTarget,
        changeOrigin: true,
      },
    },
  },
  test: {
    environment: 'jsdom',
    globals: true,
    include: ['src/**/*.spec.ts'],
  },
})
