import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { AuthShell } from '../../src/auth/AuthShell';
import { messages } from '../../src/i18n/messages';
import { renderWithProviders } from '../test-utils';

function mockAuthFetch(state: { loggedOutAll: boolean }) {
  global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input.toString();
    const method = init?.method ?? 'GET';

    if (url === '/auth/login' && method === 'POST') {
      return new Response(JSON.stringify({ status: 'ok', session_token: 's1', csrf_token: 'c1' }), { status: 200 });
    }
    if (url === '/auth/sessions' && method === 'GET') {
      return new Response(JSON.stringify({ sessions: [
        { id: 's1', created_at: new Date(0).toISOString(), last_used_at: new Date(0).toISOString(), client_descriptor: 'This device', is_current: true },
        { id: 's2', created_at: new Date(0).toISOString(), last_used_at: new Date(0).toISOString(), client_descriptor: 'Another device', is_current: false },
      ] }), { status: 200 });
    }
    if (url === '/auth/logout-all' && method === 'POST') {
      state.loggedOutAll = true;
      return new Response(JSON.stringify({ status: 'ok' }), { status: 200 });
    }
    return new Response(JSON.stringify({}), { status: 200 });
  }) as typeof fetch;
}

describe('AuthShell "sign out everywhere" (feature 026)', () => {
  it('calls logout-all and returns to the login view', async () => {
    const state = { loggedOutAll: false };
    mockAuthFetch(state);
    const user = userEvent.setup();
    renderWithProviders(<AuthShell t={messages['en-US']} />);

    await user.type(screen.getByLabelText('Email'), 'a@example.com');
    await user.type(screen.getByLabelText('Password'), 'Str0ng!Pass');
    await user.click(screen.getByRole('button', { name: 'Log in' }));

    await screen.findByText('Another device');
    await user.click(screen.getByRole('button', { name: 'Sign out everywhere' }));

    await waitFor(() => expect(state.loggedOutAll).toBe(true));
    expect(await screen.findByRole('heading', { name: 'Log in' })).toBeTruthy();
  });
});
