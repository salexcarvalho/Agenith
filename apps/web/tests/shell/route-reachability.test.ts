import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { NAV_ITEMS } from '../../src/shell/routes';

describe('available navigation routes have concrete screen composition', () => {
  const featurePage = readFileSync(`${process.cwd()}/src/shell/FeaturePage.tsx`, 'utf8');

  it.each(NAV_ITEMS.filter((item) => item.available))('$path is explicitly composed', ({ path }) => {
    expect(featurePage).toContain(`item.path === '${path}'`);
  });

  it('keeps the generic title-only fallback restricted to unavailable/future routes', () => {
    expect(NAV_ITEMS.every((item) => item.available)).toBe(true);
    expect(featurePage).toContain('!item.available');
  });
});
