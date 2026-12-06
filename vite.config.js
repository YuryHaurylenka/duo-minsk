import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { resolve } from 'node:path';
export default defineConfig({
  root: 'frontend',
  plugins: [react()],
  // public/ also holds hand-maintained static files, so the build script cleans only generated outputs.
  build: { outDir: resolve(process.cwd(), 'public'), emptyOutDir: false, assetsDir: 'assets', rollupOptions: { output: { manualChunks: { charts: ['recharts'], motion: ['framer-motion'], supabase: ['@supabase/supabase-js'], icons: ['lucide-react'], maps: ['leaflet', 'react-leaflet'] } } } },
  server: { proxy: { '/api': 'http://127.0.0.1:8000' } }
});
