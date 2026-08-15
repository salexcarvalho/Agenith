import * as fs from 'fs';
import * as path from 'path';

const API_FILE = path.join(__dirname, '../../src/notifications/api.ts');

// contracts/mobile-push-api.md's exact documented paths (FR-017-equivalent discipline, mirrors 019).
const ALLOWED_PATH_PREFIXES = ['/notifications/devices', '/notifications/preferences'];

function extractCalledPaths(source: string): string[] {
  const matches = [...source.matchAll(/apiFetch(?:<[^>]*>)?\(\s*[`'"]([^`'"]+)[`'"]/g)];
  return matches.map((m) => m[1].split('${')[0]);
}

describe('020 notifications/api.ts calls only the documented device/preferences endpoints', () => {
  it('every apiFetch call target starts with an allowed prefix', () => {
    const paths = extractCalledPaths(fs.readFileSync(API_FILE, 'utf-8'));
    expect(paths.length).toBeGreaterThan(0);
    for (const called of paths) {
      expect(ALLOWED_PATH_PREFIXES.some((prefix) => called.startsWith(prefix))).toBe(true);
    }
  });
});
