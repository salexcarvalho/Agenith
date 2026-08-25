import { execFile } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { promisify } from 'node:util';
import { expect, type APIRequestContext, type Page } from '@playwright/test';

const execFileAsync = promisify(execFile);
// `__dirname` does not exist under Playwright's ESM loader.
const REPO_ROOT = fileURLToPath(new URL('../../..', import.meta.url));

/** Drops the `auth:*` counters so a re-run is not blocked by the previous one.
 *
 *  Registration is limited to 5 per 15 minutes per client IP, and a full journey run registers
 *  once per spec — past that, sign-up fails for a reason the product never hits in real use.
 *  These counters are ephemeral and explicitly non-authoritative (Constitution X), so clearing
 *  them changes no product state. `scripts/validate/run.py` does exactly the same thing. */
export async function clearRateLimits(): Promise<void> {
  try {
    await execFileAsync(
      'docker',
      ['compose', 'exec', '-T', 'redis', 'sh', '-c', "redis-cli --scan --pattern 'auth:*' | xargs -r redis-cli del"],
      { cwd: REPO_ROOT },
    );
  } catch (error) {
    console.warn(`could not clear the rate-limit counters: ${String(error)}`);
  }
}

export const PASSWORD = 'Str0ng!Pass';
const MAILPIT = process.env.AGENITH_MAILPIT_URL ?? 'http://localhost:8025';
const TOKEN = /[A-Za-z0-9_-]{20,}/g;

/** Unique per run so a re-run never collides with a previous account. */
export function uniqueEmail(label: string): string {
  return `e2e-${label}-${Date.now()}@example.com`;
}

/** Newest token delivered to `email` whose message mentions `kind`.
 *
 *  Polls: SMTP delivery and Mailpit's search index both lag the API response that triggered
 *  the mail. Mirrors `scripts/validate/check_002_identity.py`, which does the same thing. */
export async function mailToken(
  request: APIRequestContext,
  email: string,
  kind: string,
  attempts = 40,
): Promise<string> {
  for (let attempt = 0; attempt < attempts; attempt += 1) {
    const search = await request.get(`${MAILPIT}/api/v1/search?query=${encodeURIComponent(`to:${email}`)}`);
    const found = search.ok() ? ((await search.json()).messages ?? []) : [];
    // Mailpit's `to:` query is a tokenized full-text match, not an equality test — on a busy
    // mailbox it returns a neighbour's message, and using that token verifies the wrong account.
    const messages = found.filter((message: { To?: { Address?: string }[] }) =>
      (message.To ?? []).some((recipient) => recipient.Address?.toLowerCase() === email.toLowerCase()),
    );
    for (const message of messages) {
      const detail = await request.get(`${MAILPIT}/api/v1/message/${message.ID}`);
      if (!detail.ok()) continue;
      const payload = await detail.json();
      const body = `${payload.Text ?? ''}\n${payload.HTML ?? ''}`;
      if (!body.toLowerCase().includes(kind.toLowerCase())) continue;
      const candidates = body.match(TOKEN) ?? [];
      if (candidates.length > 0) {
        return candidates.reduce((longest, candidate) => (candidate.length > longest.length ? candidate : longest));
      }
    }
    await new Promise((resolve) => setTimeout(resolve, 500));
  }
  throw new Error(`no "${kind}" mail with a token arrived for ${email}`);
}

/** The CSRF cookie the API sets at login; every non-GET must echo it back as a header. */
async function csrf(page: Page): Promise<string> {
  const cookies = await page.context().cookies();
  const token = cookies.find((cookie) => cookie.name === 'agenith_csrf')?.value;
  expect(token, 'agenith_csrf cookie is missing — the session was never established').toBeTruthy();
  return token as string;
}

/** POST through the page's own origin so Vite proxies it to the API and the browser context
 *  keeps the session cookies. Seeding the *data* over HTTP keeps each spec focused on what only
 *  a browser can prove: rendering, navigation and refresh-safety. */
export async function apiPost(page: Page, path: string, body?: unknown): Promise<Record<string, never> & Record<string, unknown>> {
  const response = await page.request.post(path, {
    headers: { 'X-CSRF-Token': await csrf(page), 'Content-Type': 'application/json' },
    data: body ?? {},
  });
  expect(response.status(), `${path} -> ${await response.text()}`).toBeLessThan(300);
  return response.json();
}

export async function apiGet(page: Page, path: string) {
  const response = await page.request.get(path);
  expect(response.status(), `${path} -> ${await response.text()}`).toBe(200);
  return response.json();
}

/** Registers, verifies and signs a brand-new account in — through the real UI, once, so the
 *  screens themselves stay covered instead of being bypassed by API calls. */
export async function signUpThroughUi(page: Page, label: string): Promise<string> {
  const email = uniqueEmail(label);
  await clearRateLimits();
  await page.goto('/');

  await page.getByRole('button', { name: "Don't have an account? Sign up" }).click();
  await page.getByRole('heading', { name: 'Create your account' }).waitFor();
  await page.getByLabel('Email').fill(email);
  // The password input sits inside a <label> that also wraps the show/hide button, so its
  // accessible name is not reliably just "Password" — target the control itself.
  await page.locator('input[type="password"]').fill(PASSWORD);
  await page.getByRole('button', { name: 'Register', exact: true }).click();
  await expect(page.getByText('Check your email to verify your account.')).toBeVisible();

  const token = await mailToken(page.request, email, 'verif');
  await page.getByRole('heading', { name: 'Verify your email' }).waitFor();
  await page.getByLabel('Token').fill(token);
  await page.getByRole('button', { name: 'Verify', exact: true }).click();
  await expect(page.getByText('Your account is verified. You can log in now.')).toBeVisible();

  await page.getByLabel('Email').fill(email);
  await page.locator('input[type="password"]').fill(PASSWORD);
  await page.getByRole('button', { name: 'Log in', exact: true }).click();

  return email;
}
