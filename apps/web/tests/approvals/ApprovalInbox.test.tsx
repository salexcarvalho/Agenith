import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { ApprovalInbox } from '../../src/features/approvals/ApprovalInbox';
import { renderWithProviders } from '../test-utils';
import { mockApprovalsFetch, seedPendingRequest } from './mockApprovalsFetch';

describe('ApprovalInbox', () => {
  it('shows the empty state when there are no requests', async () => {
    mockApprovalsFetch();
    renderWithProviders(<ApprovalInbox projectId="proj1" />);
    expect(await screen.findByText(/No pending requests|Nenhuma solicitação pendente/)).toBeTruthy();
  });

  it('lists a pending request and approves it with a rationale', async () => {
    const state = mockApprovalsFetch();
    seedPendingRequest(state, 'req-1');
    const user = userEvent.setup();
    renderWithProviders(<ApprovalInbox projectId="proj1" />);

    await screen.findByText('EXTERNAL_WRITE');
    const input = screen.getByPlaceholderText(/Explain your decision|Explique sua decisão/);
    await user.type(input, 'Reviewed and safe.');
    await user.click(screen.getByRole('button', { name: /Approve|Aprovar/ }));

    expect(await screen.findByText(/approved/)).toBeTruthy();
  });

  it('surfaces a server error (e.g. self-approval rejection) without crashing', async () => {
    const state = mockApprovalsFetch();
    seedPendingRequest(state, 'req-2');
    global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = typeof input === 'string' ? input : input.toString();
      if (url.match(/\/decisions$/) && (init?.method ?? 'GET') === 'POST') {
        return new Response(JSON.stringify({ detail: { error: { code: 'self_approval_rejected' } } }), { status: 403 });
      }
      if (url.match(/\/approvals\/requests$/)) {
        return new Response(JSON.stringify(state.requests), { status: 200 });
      }
      return new Response(JSON.stringify({}), { status: 200 });
    }) as typeof fetch;

    const user = userEvent.setup();
    renderWithProviders(<ApprovalInbox projectId="proj1" />);

    await screen.findByText('EXTERNAL_WRITE');
    const input = screen.getByPlaceholderText(/Explain your decision|Explique sua decisão/);
    await user.type(input, 'trying to approve my own action');
    await user.click(screen.getByRole('button', { name: /Approve|Aprovar/ }));

    expect(await screen.findByRole('alert')).toBeTruthy();
  });
});
