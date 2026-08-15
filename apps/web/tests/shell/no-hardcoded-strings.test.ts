import { describe, it, expect } from 'vitest';
import { readdirSync, readFileSync } from 'node:fs';
import { resolve, join } from 'node:path';

// SC-003: zero user-facing strings in shell/ components hardcoded outside the translation
// catalog. Heuristic: no JSX text child (a letter immediately after `>`, before the next `<`)
// anywhere in src/shell/**/*.tsx — every piece of copy must instead be a `{t.foo}` expression.
const SHELL_DIR = resolve(__dirname, '../../src/shell');

function listTsxFiles(dir: string): string[] {
  const entries = readdirSync(dir, { withFileTypes: true });
  return entries.flatMap((entry) => {
    const full = join(dir, entry.name);
    if (entry.isDirectory()) return listTsxFiles(full);
    return entry.name.endsWith('.tsx') ? [full] : [];
  });
}

describe('shell/ components have no hardcoded user-facing strings (US3, SC-003)', () => {
  const files = listTsxFiles(SHELL_DIR);

  it('found at least one shell component to scan', () => {
    expect(files.length).toBeGreaterThan(0);
  });

  it.each(files.map((f) => [f.replace(SHELL_DIR, 'shell'), f]))(
    '%s has no literal JSX text children',
    (_label, file) => {
      const source = readFileSync(file, 'utf-8');
      const jsxTextPattern = />\s*[A-Za-z][\w\s.,'!?()-]*</g;
      const matches = source.match(jsxTextPattern) ?? [];
      expect(matches).toEqual([]);
    },
  );
});
