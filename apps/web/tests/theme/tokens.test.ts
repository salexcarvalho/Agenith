import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, it, expect } from 'vitest';

/**
 * Contrast gate for the design tokens. Reads `src/theme/tokens.css` itself, so a token
 * edit that breaks WCAG fails here — an earlier version of this file hard-coded the hex
 * values inline, which meant it asserted arithmetic rather than the shipped palette.
 */
const TOKENS_CSS = readFileSync(resolve(__dirname, '../../src/theme/tokens.css'), 'utf-8');

/** Extracts the token values declared inside the first block matching `selector`. */
function readTokenBlock(selector: string): Record<string, string> {
  const start = TOKENS_CSS.indexOf(selector);
  if (start === -1) throw new Error(`selector not found in tokens.css: ${selector}`);
  const open = TOKENS_CSS.indexOf('{', start);
  const close = TOKENS_CSS.indexOf('}', open);
  const block = TOKENS_CSS.slice(open + 1, close);
  const tokens: Record<string, string> = {};
  for (const line of block.split('\n')) {
    const match = line.match(/^\s*(--[\w-]+):\s*([^;]+);/);
    if (match) tokens[match[1]] = match[2].trim();
  }
  return tokens;
}

function parseHex(hex: string): [number, number, number] {
  const value = hex.trim().replace('#', '');
  const full = value.length === 3 ? value.split('').map((c) => c + c).join('') : value;
  return [
    parseInt(full.slice(0, 2), 16),
    parseInt(full.slice(2, 4), 16),
    parseInt(full.slice(4, 6), 16),
  ];
}

function relativeLuminance(r: number, g: number, b: number): number {
  const [rs, gs, bs] = [r, g, b].map((channel) => {
    const c = channel / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * rs + 0.7152 * gs + 0.0722 * bs;
}

function contrastRatio(foreground: string, background: string): number {
  const l1 = relativeLuminance(...parseHex(foreground));
  const l2 = relativeLuminance(...parseHex(background));
  return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
}

const THEMES = {
  light: readTokenBlock(':root {'),
  dark: readTokenBlock(":root[data-theme='dark']"),
} as const;

/** WCAG 2.1 AA: 4.5:1 for body text, 3:1 for non-text UI (focus ring, borders). */
const TEXT_PAIRS: Array<[fg: string, bg: string]> = [
  ['--color-text-primary', '--color-surface-primary'],
  ['--color-text-primary', '--color-surface-secondary'],
  ['--color-text-primary', '--color-surface-tertiary'],
  ['--color-text-secondary', '--color-surface-primary'],
  ['--color-text-tertiary', '--color-surface-primary'],
  ['--color-text-inverted', '--color-accent'],
  ['--color-success', '--color-surface-primary'],
  ['--color-warning', '--color-surface-primary'],
  ['--color-error', '--color-surface-primary'],
];

describe('theme/tokens.css', () => {
  for (const [theme, tokens] of Object.entries(THEMES)) {
    describe(`${theme} theme`, () => {
      it('declares every token the other theme declares', () => {
        const other = theme === 'light' ? THEMES.dark : THEMES.light;
        const colorKeys = (t: Record<string, string>) =>
          Object.keys(t).filter((k) => k.startsWith('--color-')).sort();
        expect(colorKeys(tokens)).toEqual(colorKeys(other));
      });

      it.each(TEXT_PAIRS)('%s on %s meets WCAG AA 4.5:1', (fg, bg) => {
        expect(tokens[fg], `${fg} missing`).toBeDefined();
        expect(tokens[bg], `${bg} missing`).toBeDefined();
        expect(contrastRatio(tokens[fg], tokens[bg])).toBeGreaterThanOrEqual(4.5);
      });

      it('focus ring meets the 3:1 non-text minimum on every surface', () => {
        for (const surface of [
          '--color-surface-primary',
          '--color-surface-secondary',
          '--color-surface-tertiary',
        ]) {
          expect(
            contrastRatio(tokens['--color-focus-ring'], tokens[surface]),
            `focus ring on ${surface}`,
          ).toBeGreaterThanOrEqual(3);
        }
      });
    });
  }

  it('defines the spacing, typography and radius scales', () => {
    const light = THEMES.light;
    for (const token of [
      '--space-1',
      '--space-2',
      '--font-size-sm',
      '--font-family-base',
      '--radius-sm',
      '--radius-md',
    ]) {
      expect(light[token], `${token} missing from tokens.css`).toBeDefined();
    }
  });
});
