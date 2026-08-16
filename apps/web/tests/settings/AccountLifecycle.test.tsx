import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { AccountLifecycle } from '../../src/features/settings/AccountLifecycle';
import { renderWithProviders } from '../test-utils';

function mockLifecycleFetch(options: { blockDeactivate?: boolean; blockDelete?: boolean } = {}) {
  global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input.toString();
    const method = init?.method ?? 'GET';

    if (url === '/auth/account/deactivate' && method === 'POST') {
      if (options.blockDeactivate) {
        return new Response(
          JSON.stringify({
            detail: { error: { code: 'last_active_owner', organization_ids: ['org-1'] } },
          }),
          { status: 409 },
        );
      }
      return new Response(null, { status: 204 });
    }

    if (url === '/auth/account/delete' && method === 'POST') {
      const body = JSON.parse((init?.body as string) ?? '{}');
      if (options.blockDelete) {
        return new Response(
          JSON.stringify({
            detail: { error: { code: 'last_active_owner', organization_ids: ['org-1'] } },
          }),
          { status: 409 },
        );
      }
      if (body.confirmation !== 'DELETE') {
        return new Response(
          JSON.stringify({ detail: { error: { code: 'confirmation_mismatch' } } }),
          { status: 422 },
        );
      }
      return new Response(null, { status: 204 });
    }

    return new Response(JSON.stringify({}), { status: 200 });
  }) as typeof fetch;
}

describe('AccountLifecycle (feature 025)', () => {
  it('blocks self-deactivation when the account is the sole active OWNER', async () => {
    mockLifecycleFetch({ blockDeactivate: true });
    const user = userEvent.setup();

    renderWithProviders(<AccountLifecycle />);

    await user.click(screen.getByRole('button', { name: 'Deactivate my account' }));
    await user.click(screen.getAllByRole('button', { name: 'Deactivate my account' })[1]);

    expect(
      await screen.findByText(
        'You are the only OWNER of an Organization. Transfer ownership before deactivating.',
      ),
    ).toBeTruthy();
  });

  it('the delete button stays disabled until the confirmation phrase is typed exactly', async () => {
    mockLifecycleFetch();
    const user = userEvent.setup();
    renderWithProviders(<AccountLifecycle />);

    const deleteButton = screen.getByRole('button', { name: 'Delete my account' }) as HTMLButtonElement;
    expect(deleteButton.disabled).toBe(true);

    await user.type(screen.getByLabelText('Type DELETE to confirm'), 'delete');
    expect(deleteButton.disabled).toBe(true);

    await user.clear(screen.getByLabelText('Type DELETE to confirm'));
    await user.type(screen.getByLabelText('Type DELETE to confirm'), 'DELETE');
    await waitFor(() => expect(deleteButton.disabled).toBe(false));
  });
});
