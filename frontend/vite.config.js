import path from 'node:path';
import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';
export default defineConfig({
    plugins: [react()],
    resolve: {
        alias: {
            react: path.resolve(__dirname, 'node_modules/react'),
            'react-dom': path.resolve(__dirname, 'node_modules/react-dom'),
            '@testing-library/react': path.resolve(__dirname, 'node_modules/@testing-library/react'),
            '@testing-library/jest-dom/vitest': path.resolve(__dirname, 'node_modules/@testing-library/jest-dom/vitest.js'),
        },
    },
    server: {
        port: 5173,
        fs: {
            allow: ['..'],
        },
        proxy: {
            '/api': {
                target: 'http://127.0.0.1:8000',
                changeOrigin: true,
            },
        },
    },
    test: {
        environment: 'jsdom',
        globals: true,
        setupFiles: ['./src/test/setup.ts'],
        include: ['src/**/*.test.{ts,tsx}', '../tests/frontend/**/*.test.{ts,tsx}'],
    },
});
