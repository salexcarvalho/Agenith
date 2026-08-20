import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { AuthShell } from '../../src/auth/AuthShell';
import { messages } from '../../src/i18n/messages';
import { renderWithProviders } from '../test-utils';

function mockFetch(handlers: Record<string, (body: Record<string, unknown>) => Response>) {
  global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input.toString();
    const handler = handlers[url];
    if (handler) return handler(JSON.parse(String(init?.body ?? '{}')));
    return new Response(JSON.stringify({}), { status: 200 });
  }) as typeof fetch;
}

afterEach(() => {
  window.history.replaceState(null, '', '/');
});

describe('Google social login (feature 036)', () => {
  it('start button redirects to the authorization URL', async () => {
    mockFetch({
      '/auth/google/start': () =>
        new Response(JSON.stringify({ authorization_url: 'https://accounts.google.com/o/oauth2/v2/auth?x=1' }), { status: 200 }),
    });
    const assign = vi.fn();
    Object.defineProperty(window, 'location', {
      value: { ...window.location, assign, search: '', pathname: '/' },
      writable: true,
    });

    renderWithProviders(<AuthShell t={messages['en-US']} />);
    await userEvent.setup().click(screen.getByRole('button', { name: 'Continue with Google' }));
    await waitFor(() => expect(assign).toHaveBeenCalledWith('https://accounts.google.com/o/oauth2/v2/auth?x=1'));
  });

  it('shows the unavailable message when the server has no provider configured', async () => {
    mockFetch({
      '/auth/google/start': () =>
        new Response(JSON.stringify({ detail: { error: { code: 'social_login_unavailable' } } }), { status: 503 }),
    });
    renderWithProviders(<AuthShell t={messages['en-US']} />);
    await userEvent.setup().click(screen.getByRole('button', { name: 'Continue with Google' }));
    expect(await screen.findByText('Google sign-in is not configured on this server.')).toBeTruthy();
  });

  it('completes the callback when returning with code and state', async () => {
    const calls: Record<string, unknown>[] = [];
    mockFetch({
      '/auth/google/callback': (body) => {
        calls.push(body);
        return new Response(JSON.stringify({ status: 'ok', outcome: 'created', session_token: 's', csrf_token: 'c' }), { status: 200 });
      },
    });
    Object.defineProperty(window, 'location', {
      value: { ...window.location, search: '?code=code-1&state=state-1', pathname: '/', assign: vi.fn() },
      writable: true,
    });
    const onAuthenticated = vi.fn();

    renderWithProviders(<AuthShell t={messages['en-US']} onAuthenticated={onAuthenticated} />);
    await waitFor(() => expect(calls).toHaveLength(1));
    expect(calls[0]).toEqual({ state: 'state-1', code: 'code-1' });
    await waitFor(() => expect(onAuthenticated).toHaveBeenCalled());
  });
});
