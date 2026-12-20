import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';

const server = 'http://127.0.0.1:5210';

export default defineConfig({
  plugins: [react()],
  build: { target: 'es2022' },
  server: { port: 5211, proxy: { '/api': server, '/media': server } },
  test: { include: ['src/**/*.test.js'] },
});
