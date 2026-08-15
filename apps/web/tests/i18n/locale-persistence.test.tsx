import { describe, it, expect, beforeEach } from 'vitest';
import { screen, waitFor } from '@testing-library/react';
import { usePreferences } from '../../src/preferences/usePreferences';
import { renderWithProviders, mockAuthenticatedFetch } from '../test-utils';

function Probe() {
  const { locale } = usePreferences();
  return <p data-testid="locale">{locale}</p>;
}

describe('locale persistence across sessions (US1, FR-003)', () => {
  beforeEach(() => {
    Object.defineProperty(window.navigator, 'language', { value: 'en-US', configurable: true });
  });

  it('applies the saved preference from a simulated reload, overriding the browser default', async () => {
    mockAuthenticatedFetch({ locale: 'pt-BR', theme: 'system' });

    renderWithProviders(<Probe />);

    await waitFor(() => {
      expect(screen.getByTestId('locale').textContent).toBe('pt-BR');
    });
  });
});
