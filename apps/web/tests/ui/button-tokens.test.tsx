import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { Button } from '../../src/ui/Button';

/**
 * Button styling must stay in CSS classes driven by design tokens. It used to be built from an
 * inline `style` object, which cannot express `:hover`, `:active` or `:disabled` at all — and an
 * inline background also outranks any rule a stylesheet might add later. These tests pin both
 * halves: the component emits classes (not inline styles), and the stylesheet defines every
 * interaction state against tokens rather than literal colors.
 */
const SHELL_CSS = readFileSync(resolve(__dirname, '../../src/shell/shell.css'), 'utf-8');

function buttonRule(selector: string): string {
  const index = SHELL_CSS.indexOf(selector);
  expect(index, `${selector} missing from shell.css`).toBeGreaterThan(-1);
  const open = SHELL_CSS.indexOf('{', index);
  return SHELL_CSS.slice(open + 1, SHELL_CSS.indexOf('}', open));
}

describe('Button', () => {
  it('renders a native button carrying the design-system classes', () => {
    render(<Button>Click me</Button>);
    const button = screen.getByRole('button', { name: 'Click me' });

    expect(button.className).toContain('ds-button');
    expect(button.className).toContain('ds-button-primary');
  });

  it('carries no inline styles, so stylesheet states can win', () => {
    render(<Button>Click me</Button>);
    expect(screen.getByRole('button').getAttribute('style')).toBeNull();
  });

  it.each(['primary', 'secondary', 'tertiary', 'danger'] as const)(
    '%s variant maps to its own class',
    (variant) => {
      render(<Button variant={variant}>{variant}</Button>);
      expect(screen.getByRole('button', { name: variant }).className).toContain(
        `ds-button-${variant}`,
      );
    },
  );

  it('disables and announces the loading state', () => {
    render(<Button loading>Saving</Button>);
    const button = screen.getByRole('button', { name: /Saving/ });

    expect((button as HTMLButtonElement).disabled).toBe(true);
    expect(button.getAttribute('aria-busy')).toBe('true');
  });

  it('is not busy when idle', () => {
    render(<Button>Idle</Button>);
    expect(screen.getByRole('button').getAttribute('aria-busy')).toBeNull();
  });

  it('resolves its base styling from tokens, never literal values', () => {
    const base = buttonRule('.ds-button {');

    expect(base).toContain('var(--font-family-base)');
    expect(base).toContain('var(--font-size-sm)');
    expect(base).toContain('var(--space-');
    expect(base).toContain('var(--radius-');
    expect(base).toContain('var(--transition-base)');
    expect(base).not.toMatch(/#[0-9a-fA-F]{3,8}/);
  });

  it.each(['primary', 'secondary', 'tertiary', 'danger'])(
    '%s variant defines hover and active states',
    (variant) => {
      expect(SHELL_CSS).toContain(`.ds-button-${variant}:hover:not(:disabled)`);
      expect(SHELL_CSS).toContain(`.ds-button-${variant}:active:not(:disabled)`);
    },
  );

  it('defines a disabled state', () => {
    expect(buttonRule('.ds-button:disabled')).toContain('not-allowed');
  });

  it('honours reduced-motion for the loading spinner', () => {
    expect(SHELL_CSS).toContain('@media (prefers-reduced-motion: reduce)');
  });
});
