import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/health': {
        target: process.env.AGENITH_API_URL ?? 'http://api:8000',
        changeOrigin: true,
      },
      '/auth': {
        target: process.env.AGENITH_API_URL ?? 'http://api:8000',
        changeOrigin: true,
      },
      '/users': {
        target: process.env.AGENITH_API_URL ?? 'http://api:8000',
        changeOrigin: true,
      },
    },
  },
});

