import { describe, it, expect, beforeEach } from 'vitest';
import { screen } from '@testing-library/react';
import { useThemeContext } from '../../src/theme/ThemeProvider';
import { renderWithProviders, mockUnauthenticatedFetch } from '../test-utils';
import { setMediaQueryMatches, resetMediaQueries } from '../setup';

function Probe() {
  const { mode, effectiveTheme } = useThemeContext();
  return (
    <p data-testid="probe">
      {mode}:{effectiveTheme}
    </p>
  );
}

describe('theme defaults to following the OS preference (US2, FR-006)', () => {
  beforeEach(() => {
    resetMediaQueries();
    mockUnauthenticatedFetch();
  });

  it('follows a dark OS preference when no preference has been set', () => {
    setMediaQueryMatches('(prefers-color-scheme: dark)', true);

    renderWithProviders(<Probe />);

    expect(screen.getByTestId('probe').textContent).toBe('system:dark');
  });

  it('follows a light OS preference when no preference has been set', () => {
    setMediaQueryMatches('(prefers-color-scheme: dark)', false);

    renderWithProviders(<Probe />);

    expect(screen.getByTestId('probe').textContent).toBe('system:light');
  });
});
