import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  test: {
    // Playwright specs live in e2e/ and must never be collected by vitest.
    exclude: ['node_modules/**', 'e2e/**'],
    environment: 'jsdom',
    globals: true,
    setupFiles: ['./tests/setup.ts'],
    // The 5s default flakes under CI/loaded-machine contention (the mobile Jest suite
    // hit exactly that); the whole run still finishes in ~16s.
    testTimeout: 20000,
    hookTimeout: 20000,
    coverage: {
      provider: 'v8',
      // `lcovonly`, not `lcov`: the latter also writes a 3MB HTML tree under coverage/, and
      // the dev container bind-mounts this directory — Vite's watcher crashed with
      // `EINVAL scandir /app/coverage/src` and took the web service down.
      reporter: ['text-summary', 'lcovonly'],
      include: ['src/**/*.{ts,tsx}'],
      // Floors, not targets. Set just under the 2026-08-23 measurement (81.3% statements,
      // 81.7% branches, 69.6% functions) so a real regression fails the build while normal
      // churn does not. Raise them when the numbers rise; never lower them to make CI pass.
      thresholds: { statements: 78, branches: 78, functions: 66, lines: 78 },
    },
  },
});
