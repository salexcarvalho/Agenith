import { describe, it, expect, beforeEach } from 'vitest';
import { screen, fireEvent } from '@testing-library/react';
import { ThemeSwitcher } from '../../src/theme/ThemeSwitcher';
import { useThemeContext } from '../../src/theme/ThemeProvider';
import { renderWithProviders, mockUnauthenticatedFetch } from '../test-utils';
import { setMediaQueryMatches, resetMediaQueries } from '../setup';

function Probe() {
  const { effectiveTheme } = useThemeContext();
  return <p data-testid="effective">{effectiveTheme}</p>;
}

describe('explicit theme choice overrides OS changes (US2, FR-007)', () => {
  beforeEach(() => {
    resetMediaQueries();
    mockUnauthenticatedFetch();
    setMediaQueryMatches('(prefers-color-scheme: dark)', false);
  });

  it('stays on Dark after the user selects it, even when the OS switches to light', () => {
    renderWithProviders(
      <>
        <ThemeSwitcher />
        <Probe />
      </>,
    );

    fireEvent.click(screen.getByRole('radio', { name: 'Dark' }));

    expect(screen.getByTestId('effective').textContent).toBe('dark');

    // Simulate a live OS change to light — explicit selection must not follow it.
    setMediaQueryMatches('(prefers-color-scheme: dark)', false);

    expect(screen.getByTestId('effective').textContent).toBe('dark');
  });
});
