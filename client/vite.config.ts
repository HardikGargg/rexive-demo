import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    headers: {
      // Allow Firebase Auth popup to communicate back (fixes COOP warning)
      'Cross-Origin-Opener-Policy': 'same-origin-allow-popups',
    },
  },
});
