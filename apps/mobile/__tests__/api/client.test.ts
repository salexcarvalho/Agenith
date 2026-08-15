import * as fs from 'fs';
import * as path from 'path';

const CLIENT_SOURCE = fs.readFileSync(path.join(__dirname, '../../src/api/client.ts'), 'utf-8');

// The exact 002/003 paths documented in contracts/mobile-consumed-api.md — no mobile-specific
// endpoint is allowed to exist here (FR-001, FR-013).
const ALLOWED_PATH_PREFIXES = ['/auth/login', '/auth/logout', '/users/me/preferences', '/organizations', '/workspaces', '/projects/'];

function extractCalledPaths(source: string): string[] {
  const matches = [...source.matchAll(/apiFetch(?:<[^>]*>)?\(\s*[`'"]([^`'"]+)[`'"]/g)];
  return matches.map((m) => m[1].split('${')[0]);
}

describe('client.ts calls only documented 002/003 endpoints', () => {
  it('every apiFetch call target starts with an allowed 002/003 path', () => {
    const paths = extractCalledPaths(CLIENT_SOURCE);
    expect(paths.length).toBeGreaterThan(0);
    for (const called of paths) {
      expect(ALLOWED_PATH_PREFIXES.some((prefix) => called.startsWith(prefix))).toBe(true);
    }
  });

  it('does not reference any /mobile-only path segment', () => {
    expect(CLIENT_SOURCE).not.toMatch(/\/mobile\//);
  });
});
