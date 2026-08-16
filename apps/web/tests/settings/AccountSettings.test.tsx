import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { AccountSettings } from '../../src/features/settings/AccountSettings';
import { renderWithProviders } from '../test-utils';

function mockAccountSettingsFetch() {
  let currentPassword = 'Str0ng!Pass';

  global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input.toString();
    const method = init?.method ?? 'GET';

    if (url === '/users/me' && method === 'GET') {
      return new Response(
        JSON.stringify({ id: 'u1', email: 'ada@example.com', display_name: null, avatar_url: null }),
        { status: 200 },
      );
    }

    if (url === '/invitations/mine' && method === 'GET') {
      return new Response(JSON.stringify({ invitations: [] }), { status: 200 });
    }

    if (url === '/auth/change-password' && method === 'POST') {
      const body = JSON.parse((init?.body as string) ?? '{}');
      if (body.current_password !== currentPassword) {
        return new Response(
          JSON.stringify({ detail: { error: { code: 'invalid_current_password' } } }),
          { status: 401 },
        );
      }
      currentPassword = body.new_password;
      return new Response(JSON.stringify({ status: 'ok' }), { status: 200 });
    }

    return new Response(JSON.stringify({}), { status: 200 });
  }) as typeof fetch;
}

describe('AccountSettings (feature 023 — Settings never existed before this)', () => {
  it('shows the specific wrong-current-password error on a failed change', async () => {
    mockAccountSettingsFetch();
    const user = userEvent.setup();
    renderWithProviders(<AccountSettings />);

    await screen.findByText('ada@example.com');
    await user.type(screen.getByLabelText('Current password'), 'WrongPassword!');
    await user.type(screen.getByLabelText('New password'), 'Ev3nStr0nger!Pass');
    await user.click(screen.getByRole('button', { name: 'Change password' }));

    expect(await screen.findByText('Current password is incorrect.')).toBeTruthy();
  });

  it('changes the password successfully with the correct current password', async () => {
    mockAccountSettingsFetch();
    const user = userEvent.setup();
    renderWithProviders(<AccountSettings />);

    await screen.findByText('ada@example.com');
    await user.type(screen.getByLabelText('Current password'), 'Str0ng!Pass');
    await user.type(screen.getByLabelText('New password'), 'Ev3nStr0nger!Pass');
    await user.click(screen.getByRole('button', { name: 'Change password' }));

    await waitFor(() => expect(screen.getByText('Password changed.')).toBeTruthy());
  });
});
