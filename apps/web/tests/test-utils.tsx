import type { ReactElement } from 'react';
import { render } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import { LocaleProvider } from '../src/i18n/LocaleProvider';
import { PreferencesProvider } from '../src/preferences/PreferencesProvider';
import { ThemeProvider } from '../src/theme/ThemeProvider';

export function renderWithProviders(ui: ReactElement, { route = '/' }: { route?: string } = {}) {
  return render(
    <MemoryRouter initialEntries={[route]}>
      <LocaleProvider>
        <ThemeProvider>
          <PreferencesProvider>{ui}</PreferencesProvider>
        </ThemeProvider>
      </LocaleProvider>
    </MemoryRouter>,
  );
}

/** Mocks global fetch to answer `GET /users/me/preferences` as unauthenticated (401). */
export function mockUnauthenticatedFetch() {
  global.fetch = (async () => new Response(null, { status: 401 })) as typeof fetch;
}

/** Mocks global fetch to answer `GET /users/me/preferences` with the given saved preference. */
export function mockAuthenticatedFetch(preferences: { locale?: string; theme?: string }) {
  global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input.toString();
    if (url.includes('/users/me/preferences') && (!init?.method || init.method === 'GET')) {
      return new Response(JSON.stringify(preferences), { status: 200 });
    }
    return new Response(JSON.stringify(preferences), { status: 200 });
  }) as typeof fetch;
}
