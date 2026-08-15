import { describe, it, expect, beforeEach } from 'vitest';
import { screen, waitFor } from '@testing-library/react';
import { usePreferences } from '../../src/preferences/usePreferences';
import { renderWithProviders, mockAuthenticatedFetch } from '../test-utils';
import { setMediaQueryMatches, resetMediaQueries } from '../setup';

function Probe() {
  const { mode } = usePreferences();
  return <p data-testid="mode">{mode}</p>;
}

describe('theme persistence across sessions (US2, FR-008)', () => {
  beforeEach(() => {
    resetMediaQueries();
    setMediaQueryMatches('(prefers-color-scheme: dark)', false);
  });

  it('applies the saved theme from a simulated reload, overriding the system default', async () => {
    mockAuthenticatedFetch({ locale: 'en-US', theme: 'dark' });

    renderWithProviders(<Probe />);

    await waitFor(() => {
      expect(screen.getByTestId('mode').textContent).toBe('dark');
    });
  });
});
