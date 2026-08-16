import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Route, Routes } from 'react-router';
import { describe, expect, it } from 'vitest';
import { ApprovalDetail } from '../../src/features/approvals/ApprovalDetail';
import { renderWithProviders } from '../test-utils';

function mockDetailFetch(request: Record<string, unknown>, currentUserId: string) {
  global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input.toString();
    const method = init?.method ?? 'GET';

    if (url.includes('/projects/switcher')) {
      return new Response(JSON.stringify([{ id: 'p1', name: 'P1', workspace_id: 'w1', visibility: 'WORKSPACE' }]), { status: 200 });
    }
    if (url === '/users/me') {
      return new Response(JSON.stringify({ id: currentUserId, email: 'a@example.com', display_name: null, avatar_url: null }), { status: 200 });
    }
    if (url === '/projects/p1/approvals/requests/req-1' && method === 'GET') {
      return new Response(JSON.stringify(request), { status: 200 });
    }
    if (url === '/projects/p1/approvals/requests/req-1/cancel' && method === 'POST') {
      request.status = 'cancelled';
      return new Response(JSON.stringify({ id: 'req-1', status: 'cancelled' }), { status: 200 });
    }
    return new Response(JSON.stringify({}), { status: 200 });
  }) as typeof fetch;
}

const BASE_REQUEST = {
  id: 'req-1', risk_class: 'EXTERNAL_WRITE', status: 'pending',
  initiating_actor_id: 'initiator', created_at: new Date(0).toISOString(),
  action_context: {}, decisions: [],
};

describe('ApprovalDetail cancellation (feature 026)', () => {
  it('shows Cancel to the initiator of a pending request and lets them cancel it', async () => {
    const request = { ...BASE_REQUEST };
    mockDetailFetch(request, 'initiator');
    const user = userEvent.setup();
    renderWithProviders(<Routes><Route path="/approvals/:requestId" element={<ApprovalDetail />} /></Routes>, { route: '/approvals/req-1' });

    const cancelButton = await screen.findByRole('button', { name: 'Cancel request' });
    await user.click(cancelButton);

    await waitFor(() => expect(request.status).toBe('cancelled'));
  });

  it('hides Cancel from a non-initiator', async () => {
    const request = { ...BASE_REQUEST };
    mockDetailFetch(request, 'someone-else');
    renderWithProviders(<Routes><Route path="/approvals/:requestId" element={<ApprovalDetail />} /></Routes>, { route: '/approvals/req-1' });

    await screen.findByText('EXTERNAL_WRITE');
    expect(screen.queryByRole('button', { name: 'Cancel request' })).toBeNull();
  });

  it('hides Cancel once the request is no longer pending', async () => {
    const request = { ...BASE_REQUEST, status: 'approved' };
    mockDetailFetch(request, 'initiator');
    renderWithProviders(<Routes><Route path="/approvals/:requestId" element={<ApprovalDetail />} /></Routes>, { route: '/approvals/req-1' });

    await screen.findByText('EXTERNAL_WRITE');
    expect(screen.queryByRole('button', { name: 'Cancel request' })).toBeNull();
  });
});
