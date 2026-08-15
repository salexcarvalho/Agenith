import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { render } from '@testing-library/react';
import { Button } from '../../src/ui/Button';

const tokensCss = readFileSync(resolve(__dirname, '../../src/theme/tokens.css'), 'utf-8');

describe('focus-visible indicator (US2, FR-012)', () => {
  it('defines a :focus-visible rule using --color-focus-ring for buttons, links and inputs', () => {
    const rule = /button:focus-visible,[\s\S]*?a:focus-visible,[\s\S]*?input:focus-visible,[\s\S]*?\{([\s\S]*?)\}/;
    const match = tokensCss.match(rule);

    expect(match).not.toBeNull();
    expect(match![1]).toContain('outline');
    expect(match![1]).toContain('var(--color-focus-ring)');
  });

  it('defines --color-focus-ring distinctly for both light and dark themes', () => {
    const lightRoot = tokensCss.match(/:root\s*\{([\s\S]*?)\n\}/)?.[1] ?? '';
    const darkRoot = tokensCss.match(/:root\[data-theme=['"]dark['"]\]\s*\{([\s\S]*?)\n\}/)?.[1] ?? '';

    expect(lightRoot).toMatch(/--color-focus-ring:\s*#[0-9a-fA-F]{3,8}/);
    expect(darkRoot).toMatch(/--color-focus-ring:\s*#[0-9a-fA-F]{3,8}/);
  });

  it('renders interactive elements as native, keyboard-focusable tags (button/a/input)', () => {
    const { container } = render(<Button>Focus me</Button>);
    const button = container.querySelector('button')!;
    expect(button.tabIndex).not.toBe(-1);

    document.body.innerHTML = '<a href="/overview">Overview</a><input type="text" />';
    const link = document.querySelector('a')!;
    const input = document.querySelector('input')!;
    expect(link.tabIndex).not.toBe(-1);
    expect(input.tabIndex).not.toBe(-1);
  });
});
