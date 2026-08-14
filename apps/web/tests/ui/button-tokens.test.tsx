import { describe, it, expect } from 'vitest';
import { render } from '@testing-library/react';
import { Button } from '../../src/ui/Button';

describe('Button - Token Usage (FR-009)', () => {
  it('button should resolve styles from CSS custom properties', () => {
    const { container } = render(<Button>Click me</Button>);
    const button = container.querySelector('button');

    expect(button).toBeTruthy();
    const styles = button!.style;

    // Verify CSS variables are used, not hardcoded values
    expect(styles.backgroundColor).toContain('var(--color-accent)');
    expect(styles.fontFamily).toContain('var(--font-family-base)');
    expect(styles.fontSize).toContain('var(--font-size-body)');
    expect(styles.padding).toContain('var(--space-');
    expect(styles.borderRadius).toContain('var(--radius-');
  });

  it('primary variant should use --color-accent for background', () => {
    const { container } = render(<Button variant="primary">Primary</Button>);
    const button = container.querySelector('button');

    expect(button!.style.backgroundColor).toContain('var(--color-accent)');
  });

  it('secondary variant should use --color-surface-secondary', () => {
    const { container } = render(<Button variant="secondary">Secondary</Button>);
    const button = container.querySelector('button');

    expect(button!.style.backgroundColor).toContain('var(--color-surface-secondary)');
  });

  it('tertiary variant should be transparent with border', () => {
    const { container } = render(<Button variant="tertiary">Tertiary</Button>);
    const button = container.querySelector('button');

    expect(button!.style.backgroundColor).toContain('transparent');
    expect(button!.style.border).toContain('var(--color-border)');
  });

  it('should use transition token for state changes', () => {
    const { container } = render(<Button>Button</Button>);
    const button = container.querySelector('button');

    expect(button!.style.transition).toContain('var(--transition-base)');
  });
});
