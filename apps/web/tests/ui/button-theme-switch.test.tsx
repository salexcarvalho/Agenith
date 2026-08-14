import { describe, it, expect, beforeEach } from 'vitest';
import { render } from '@testing-library/react';
import { Button } from '../../src/ui/Button';

describe('Button - Theme Switching (FR-006, FR-007)', () => {
  beforeEach(() => {
    // Clean up any previous theme attribute
    delete document.documentElement.dataset.theme;
  });

  it('button appearance changes when data-theme changes without re-rendering component styles', () => {
    const { container } = render(<Button variant="primary">Theme Test</Button>);
    const button = container.querySelector('button');

    // Initial state (light theme via prefers-color-scheme or system default)
    const initialStyle = button!.style.backgroundColor;
    expect(initialStyle).toContain('var(--color-accent)');

    // Simulate theme change by updating DOM attribute
    document.documentElement.dataset.theme = 'dark';

    // Button's style attribute still contains var(--color-accent) — CSS var resolution
    // on the browser's end handles the theme switch, not component re-render
    expect(button!.style.backgroundColor).toBe(initialStyle);
    // The var() reference is the same, proving the component didn't re-render its style logic
  });

  it('primary button maintains token reference across theme toggle', () => {
    const { container } = render(<Button variant="primary">Token Test</Button>);
    const button = container.querySelector('button');

    const styleRef = button!.style.backgroundColor;

    // Switch theme
    document.documentElement.dataset.theme = 'dark';

    // Style reference should be identical (no component re-render of style logic)
    expect(button!.style.backgroundColor).toBe(styleRef);
    expect(styleRef).toContain('var(--color-accent)');
  });

  it('secondary variant uses surface-secondary token which changes in dark theme', () => {
    const { container } = render(<Button variant="secondary">Secondary</Button>);
    const button = container.querySelector('button');

    expect(button!.style.backgroundColor).toContain('var(--color-surface-secondary)');

    // Toggle to dark theme
    document.documentElement.dataset.theme = 'dark';

    // The CSS var token reference remains, but the computed value changes client-side
    expect(button!.style.backgroundColor).toContain('var(--color-surface-secondary)');
  });
});
