import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { NAV_ITEMS } from '../../src/shell/routes';

describe('available navigation routes have concrete screen composition', () => {
  const featurePage = readFileSync(`${process.cwd()}/src/shell/FeaturePage.tsx`, 'utf8');

  it.each(NAV_ITEMS.filter((item) => item.available))('$path is explicitly composed', ({ path }) => {
    expect(featurePage).toContain(`'${path}':`);
  });

  it('keeps the generic title-only fallback restricted to unavailable/future routes', () => {
    expect(NAV_ITEMS.every((item) => item.available)).toBe(true);
    expect(featurePage).toContain('!item.available');
  });
});

describe('retired routes keep working', () => {
  const main = readFileSync(`${process.cwd()}/src/main.tsx`, 'utf8');

  it('redirects the old /ai-admin path to the usage report', () => {
    // The screen was split: settings went to /settings and /integrations, the report stayed.
    // A bookmark should land somewhere real rather than on the catch-all.
    expect(main).toContain('path="/ai-admin"');
    expect(main).toContain('to="/ai-usage"');
  });
});
