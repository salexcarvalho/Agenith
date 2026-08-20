import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, it, expect, beforeEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import { Button } from '../../src/ui/Button';

/**
 * A theme switch must not require React to re-render anything: the button names a token, and
 * the token's value changes with `data-theme`. What has to hold is that the markup is
 * theme-independent (same classes before and after) and that the stylesheet resolves each
 * variant's colors from tokens the theme redefines — never from literal values.
 */
const SHELL_CSS = readFileSync(resolve(__dirname, '../../src/shell/shell.css'), 'utf-8');
const TOKENS_CSS = readFileSync(resolve(__dirname, '../../src/theme/tokens.css'), 'utf-8');

function variantRule(variant: string): string {
  const selector = `.ds-button-${variant} {`;
  const open = SHELL_CSS.indexOf('{', SHELL_CSS.indexOf(selector));
  return SHELL_CSS.slice(open + 1, SHELL_CSS.indexOf('}', open));
}

describe('Button - Theme Switching (FR-006, FR-007)', () => {
  beforeEach(() => {
    delete document.documentElement.dataset.theme;
  });

  it.each(['primary', 'secondary', 'tertiary', 'danger'] as const)(
    '%s markup is identical before and after a theme toggle',
    (variant) => {
      render(<Button variant={variant}>Theme Test</Button>);
      const button = screen.getByRole('button');
      const before = button.outerHTML;

      document.documentElement.dataset.theme = 'dark';

      expect(button.outerHTML).toBe(before);
    },
  );

  it('resolves variant colors from tokens the dark theme redefines', () => {
    const darkBlock =
      TOKENS_CSS.match(/:root\[data-theme=['"]dark['"]\]\s*\{([\s\S]*?)\n\}/)?.[1] ?? '';

    for (const [variant, token] of [
      ['primary', '--color-accent'],
      ['secondary', '--color-surface-secondary'],
      // Tertiary's hover fill is the accent wash, so its label uses the ink-grade accent
      // (`--color-accent-strong`) — same token discipline, a value that clears 4.5:1 there.
      ['tertiary', '--color-accent-strong'],
      ['danger', '--color-error'],
    ] as const) {
      expect(variantRule(variant), `${variant} should use ${token}`).toContain(`var(${token})`);
      expect(darkBlock, `${token} should be redefined for dark`).toContain(`${token}:`);
    }
  });
});
