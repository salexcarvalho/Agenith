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
      // Floors, not targets. Set just under the 2026-12-18 measurement (69.2% statements,
      // 67.1% branches, 64.1% functions, 71.5% lines) so a real regression fails the build while
      // normal churn does not. Raise them when the numbers rise; never lower them to make CI pass.
      // Recalibrated down from 78/78/66/78 when vitest moved 3.x -> 4.x (required to clear the
      // critical tinypool advisories GHSA-5gmw-xhrv-c9v3 / GHSA-85c8-ppgw-ccpr): v4's v8 provider
      // remaps through the AST and counts ~3.3k statements instead of ~9.8k, so the same suite
      // (321 tests, unchanged) reads lower. This is a measurement change, not lost coverage.
      thresholds: { statements: 67, branches: 65, functions: 62, lines: 69 },
    },
  },
});
