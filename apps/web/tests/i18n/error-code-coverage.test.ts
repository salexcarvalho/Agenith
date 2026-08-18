import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, it, expect } from 'vitest';
import { getErrorMessageKey, messages } from '../../src/i18n/messages';

/**
 * The backend answers with language-neutral error codes only (Constitution XIII); the copy
 * lives here. So every code the API can emit must resolve to a real message in BOTH locales,
 * otherwise the user gets the generic fallback for an error we already have wording for.
 */
const AUTH_CLIENT = readFileSync(resolve(__dirname, '../../src/auth/api/authClient.ts'), 'utf-8');

function declaredErrorCodes(): string[] {
  const block = AUTH_CLIENT.slice(
    AUTH_CLIENT.indexOf('export type AuthErrorCode'),
    AUTH_CLIENT.indexOf(';', AUTH_CLIENT.indexOf('export type AuthErrorCode')),
  );
  return [...block.matchAll(/'([a-z_]+)'/g)].map((match) => match[1]);
}

describe('auth error codes map to real, translated copy', () => {
  const codes = declaredErrorCodes().filter((code) => code !== 'unknown_error');

  it('finds the declared code union', () => {
    expect(codes.length).toBeGreaterThan(5);
  });

  it.each(codes)('%s resolves to a specific message, not the generic fallback', (code) => {
    expect(getErrorMessageKey(code)).not.toBe('errorGeneric');
  });

  it.each(codes)('%s has copy in every locale', (code) => {
    const key = getErrorMessageKey(code);
    for (const [locale, catalog] of Object.entries(messages)) {
      expect(catalog[key], `${key} missing from ${locale}`).toBeTruthy();
    }
  });
});
