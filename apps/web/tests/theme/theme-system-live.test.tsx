import { describe, it, expect, beforeEach } from 'vitest';
import { act, screen } from '@testing-library/react';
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

describe('"system" mode follows the OS live, no reload (US2, FR-007)', () => {
  beforeEach(() => {
    resetMediaQueries();
    mockUnauthenticatedFetch();
    setMediaQueryMatches('(prefers-color-scheme: dark)', false);
  });

  it('updates effectiveTheme immediately when the OS preference changes', () => {
    renderWithProviders(<Probe />);

    expect(screen.getByTestId('probe').textContent).toBe('system:light');

    act(() => {
      setMediaQueryMatches('(prefers-color-scheme: dark)', true);
    });

    expect(screen.getByTestId('probe').textContent).toBe('system:dark');
  });
});
