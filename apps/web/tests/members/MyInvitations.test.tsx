import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { MyInvitations } from '../../src/features/members/MyInvitations';
import { renderWithProviders } from '../test-utils';

function mockInvitationsFetch(invitations: Array<Record<string, unknown>>) {
  global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input.toString();
    const method = init?.method ?? 'GET';

    if (url === '/invitations/mine' && method === 'GET') {
      return new Response(JSON.stringify({ invitations }), { status: 200 });
    }
    if (url.startsWith('/invitations/') && url.endsWith('/accept') && method === 'POST') {
      const id = url.split('/')[2];
      const idx = invitations.findIndex((i) => i.id === id);
      if (idx >= 0) invitations.splice(idx, 1);
      return new Response(JSON.stringify({ status: 'ok' }), { status: 200 });
    }
    return new Response(JSON.stringify({}), { status: 200 });
  }) as typeof fetch;
}

describe('MyInvitations (feature 027)', () => {
  it('shows the empty state with no pending invitations', async () => {
    mockInvitationsFetch([]);
    renderWithProviders(<MyInvitations />);
    expect(await screen.findByText('No pending invitations.')).toBeTruthy();
  });

  it('lists an invitation and accepts it', async () => {
    const invitations = [
      { id: 'inv1', project_id: 'p1', project_name: 'Project Alpha', suggested_role: 'MEMBER', proposed_at: new Date(0).toISOString(), expires_at: new Date(0).toISOString() },
    ];
    mockInvitationsFetch(invitations);
    const user = userEvent.setup();
    renderWithProviders(<MyInvitations />);

    await screen.findByText('Project Alpha');
    await user.click(screen.getByRole('button', { name: 'Accept' }));

    await waitFor(() => expect(screen.getByText('No pending invitations.')).toBeTruthy());
  });
});
