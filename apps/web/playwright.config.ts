import { defineConfig, devices } from '@playwright/test';

/** End-to-end journeys against a live `make dev-up` stack.
 *
 *  This exists because feature 024's own record (`specs/024-product-convergence/validation-matrix.md`)
 *  lists the browser journeys as manually driven and therefore unrepeatable — T011 found a real
 *  SPA/API route collision on `/boards/:id` and `/tasks/:id` that no automated gate protects.
 *  The component suite (vitest) cannot see it: it needs a real server and a real page reload. */
export default defineConfig({
  testDir: './e2e',
  // A journey walks the whole product; the component-suite default is far too tight for that.
  timeout: 90_000,
  expect: { timeout: 15_000 },
  // Each journey creates its own account and tenancy, so they are independent — but the
  // registration limiter is keyed on client IP (5 per 15 minutes), so they must not race.
  workers: 1,
  fullyParallel: false,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [['list'], ['html', { open: 'never' }]] : [['list']],
  use: {
    baseURL: process.env.AGENITH_WEB_URL ?? 'http://localhost:5173',
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
});
