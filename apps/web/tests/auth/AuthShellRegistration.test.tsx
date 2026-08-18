import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { AuthShell } from '../../src/auth/AuthShell';
import { messages } from '../../src/i18n/messages';
import { renderWithProviders } from '../test-utils';

function mockAuthFetch(state: { registered: { email: string; password: string } | null }) {
  global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input.toString();
    const method = init?.method ?? 'GET';

    if (url === '/auth/register' && method === 'POST') {
      const body = JSON.parse(String(init?.body ?? '{}'));
      state.registered = body;
      return new Response(JSON.stringify({ status: 'ok', verification_required: true }), { status: 201 });
    }
    return new Response(JSON.stringify({}), { status: 200 });
  }) as typeof fetch;
}

// Regression test: the login screen had no path to the registration form (the `register` view
// existed in i18n copy only — `View` never included it and nothing rendered it), so nobody could
// create an account through the web app at all. Found via a live browser pass for spec 005;
// the fix belongs to 002's registration screens (spec.md SC-005/FR-020).
describe('AuthShell registration (regression: registration screen was unreachable)', () => {
  it('is reachable from the login view and submits to /auth/register', async () => {
    const state: { registered: { email: string; password: string } | null } = { registered: null };
    mockAuthFetch(state);
    const user = userEvent.setup();
    renderWithProviders(<AuthShell t={messages['en-US']} />);

    expect(screen.getByRole('heading', { name: 'Log in' })).toBeTruthy();
    await user.click(screen.getByRole('button', { name: "Don't have an account? Sign up" }));

    expect(await screen.findByRole('heading', { name: 'Create your account' })).toBeTruthy();
    await user.type(screen.getByLabelText('Email'), 'new-user@example.com');
    await user.type(screen.getByLabelText('Password'), 'Str0ng!Pass');
    await user.click(screen.getByRole('button', { name: 'Register' }));

    await waitFor(() => expect(state.registered).toEqual({ email: 'new-user@example.com', password: 'Str0ng!Pass' }));
    expect(await screen.findByText('Check your email to verify your account.')).toBeTruthy();
    expect(await screen.findByRole('heading', { name: 'Verify your email' })).toBeTruthy();
  });

  it('lets the user go back to login from the register view', async () => {
    mockAuthFetch({ registered: null });
    const user = userEvent.setup();
    renderWithProviders(<AuthShell t={messages['en-US']} />);

    await user.click(screen.getByRole('button', { name: "Don't have an account? Sign up" }));
    await screen.findByRole('heading', { name: 'Create your account' });
    await user.click(screen.getByRole('button', { name: 'Already have an account? Log in' }));

    expect(await screen.findByRole('heading', { name: 'Log in' })).toBeTruthy();
  });
});
