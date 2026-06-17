import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5173,
    headers: {
      // Allow Firebase Auth popup to communicate back (fixes COOP warning)
      'Cross-Origin-Opener-Policy': 'same-origin-allow-popups',
    },
  },
});
