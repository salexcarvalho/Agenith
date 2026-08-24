import { describe, it, expect, beforeEach, vi } from 'vitest';
import { act, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { usePreferences } from '../../src/preferences/usePreferences';
import { renderWithProviders } from '../test-utils';

function Probe() {
  const { locale, setLocale } = usePreferences();
  return (
    <>
      <p data-testid="locale">{locale}</p>
      <button type="button" onClick={() => setLocale('pt-BR')}>
        switch
      </button>
    </>
  );
}

/** Regression for a race the end-to-end journey found: hydration is one request started on
 *  mount, and a language picked while it is still open used to be overwritten by the stored
 *  value when it landed — and never reached the server either, because the hook did not yet
 *  know the user was authenticated. */
describe('a preference chosen during hydration is not clobbered by the hydration response', () => {
  let resolveHydration: (value: Response) => void;
  let updateCalls: unknown[];

  beforeEach(() => {
    updateCalls = [];
    global.fetch = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = typeof input === 'string' ? input : input.toString();
      if (url.includes('/users/me/preferences') && (!init?.method || init.method === 'GET')) {
        return new Promise<Response>((resolve) => {
          resolveHydration = resolve;
        });
      }
      updateCalls.push(JSON.parse(String(init?.body ?? '{}')));
      return new Response(JSON.stringify({}), { status: 200 });
    }) as typeof fetch;
  });

  it('keeps the user choice and still persists it once hydration resolves', async () => {
    const user = userEvent.setup();
    renderWithProviders(<Probe />);

    await user.click(screen.getByRole('button', { name: 'switch' }));
    expect(screen.getByTestId('locale').textContent).toBe('pt-BR');

    // The stored preference lands only now, and says something else.
    await act(async () => {
      resolveHydration(new Response(JSON.stringify({ locale: 'en-US', theme: 'system' }), { status: 200 }));
    });

    expect(screen.getByTestId('locale').textContent).toBe('pt-BR');
    await waitFor(() => {
      expect(updateCalls).toContainEqual({ locale: 'pt-BR' });
    });
  });
});
