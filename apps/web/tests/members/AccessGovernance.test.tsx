import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { AccessGovernance } from '../../src/features/members/AccessGovernance';
import { renderWithProviders } from '../test-utils';

function mockGovernanceFetch(options: { lookupMatch?: boolean } = {}) {
  const invitations: Array<Record<string, unknown>> = [];
  global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input.toString();
    const method = init?.method ?? 'GET';

    if (url === '/projects/p1/invitations' && method === 'GET') {
      return new Response(JSON.stringify({ invitations }), { status: 200 });
    }
    if (url.startsWith('/authorization-audit-events')) {
      return new Response(JSON.stringify({ events: [] }), { status: 200 });
    }
    if (url.startsWith('/projects/p1/invitations/lookup')) {
      if (options.lookupMatch === false) {
        return new Response(JSON.stringify({ detail: { error: { code: 'not_found' } } }), { status: 404 });
      }
      return new Response(JSON.stringify({ user_id: 'u2', email: 'invitee@example.com' }), { status: 200 });
    }
    if (url === '/projects/p1/invitations' && method === 'POST') {
      const body = JSON.parse(String(init?.body));
      invitations.push({ id: 'inv1', invitee_user_id: body.invitee_user_id, suggested_role: body.suggested_role, state: 'pending', proposed_at: new Date(0).toISOString(), expires_at: new Date(0).toISOString() });
      return new Response(JSON.stringify(invitations[0]), { status: 201 });
    }
    return new Response(JSON.stringify({}), { status: 200 });
  }) as typeof fetch;
}

describe('AccessGovernance email-based invite (feature 027)', () => {
  it('proposes an invitation by resolving the email to a user id', async () => {
    mockGovernanceFetch({ lookupMatch: true });
    const user = userEvent.setup();
    renderWithProviders(<AccessGovernance projectId="p1" organizationId="org1" />);

    await user.type(screen.getByLabelText('Email'), 'invitee@example.com');
    await user.click(screen.getByRole('button', { name: 'Propose invitation' }));

    expect(await screen.findByText('u2')).toBeTruthy();
  });

  it('shows a clear error when no account matches the email', async () => {
    mockGovernanceFetch({ lookupMatch: false });
    const user = userEvent.setup();
    renderWithProviders(<AccessGovernance projectId="p1" organizationId="org1" />);

    await user.type(screen.getByLabelText('Email'), 'nobody@example.com');
    await user.click(screen.getByRole('button', { name: 'Propose invitation' }));

    expect(await screen.findByText('No account found for this email.')).toBeTruthy();
    await waitFor(() => expect(screen.getByText('No project invitations.')).toBeTruthy());
  });
});
