import * as fs from 'fs';
import * as path from 'path';

const API_MODULES = [
  '../src/ideas/api.ts',
  '../src/tasks/api.ts',
  '../src/approvals/api.ts',
  '../src/activity/api.ts',
  '../src/ai-assist/api.ts',
].map((p) => path.join(__dirname, p));

// The exact 006/007/012/013 path shapes documented in
// specs/019-mobile-project-work/contracts/mobile-consumed-api.md (FR-017, SC-005) — no new
// backend route may be introduced by this feature.
const ALLOWED_PATH_PREFIXES = [
  '/projects/',
  '/ideas/',
  '/boards/',
  '/tasks/',
];

function extractCalledPaths(source: string): string[] {
  const matches = [...source.matchAll(/apiFetch(?:<[^>]*>)?\(\s*[`'"]([^`'"]+)[`'"]/g)];
  return matches.map((m) => m[1].split('${')[0]);
}

describe('019 API modules call only pre-existing 006/007/012/013 endpoints', () => {
  it('every apiFetch call target starts with an allowed prefix', () => {
    const allPaths = API_MODULES.flatMap((file) => extractCalledPaths(fs.readFileSync(file, 'utf-8')));
    expect(allPaths.length).toBeGreaterThan(0);
    for (const called of allPaths) {
      expect(ALLOWED_PATH_PREFIXES.some((prefix) => called.startsWith(prefix))).toBe(true);
    }
  });

  it('no module references a mobile-only path segment', () => {
    for (const file of API_MODULES) {
      expect(fs.readFileSync(file, 'utf-8')).not.toMatch(/\/mobile\//);
    }
  });
});
