import { fireEvent, screen, waitFor } from '@testing-library/react-native';
import React from 'react';
import ApprovalsInboxScreen from '../../app/(tabs)/organizations/[orgId]/workspaces/[workspaceId]/projects/[projectId]/approvals/index';
import { __setMockParams } from '../../__mocks__/expo-router';
import { renderWithProviders } from '../testUtils/renderWithProviders';

jest.mock('expo-router');
jest.mock('expo-secure-store');

function jsonResponse(body: unknown, status = 200) {
  return Promise.resolve(new Response(JSON.stringify(body), { status }));
}

describe('approve/reject with rationale calls the same 013 endpoint (FR-010, SC-003)', () => {
  it('posts decision + rationale to /projects/{id}/approvals/requests/{id}/decisions', async () => {
    __setMockParams({ orgId: 'org-1', workspaceId: 'ws-1', projectId: 'proj-1' });
    const fetchMock = jest.fn().mockImplementation((url: string, init?: RequestInit) => {
      if (init?.method === 'POST' && url.includes('/decisions')) {
        const body = JSON.parse(init.body as string);
        expect(body).toEqual({ decision: 'approve', rationale: 'Looks safe' });
        return jsonResponse({ approver_id: 'u1', decision: 'approve', rationale: 'Looks safe', created_at: '' }, 201);
      }
      return jsonResponse([{ id: 'req-1', risk_class: 'EXTERNAL_WRITE', status: 'pending', initiating_actor_id: 'u2', created_at: '' }]);
    });
    global.fetch = fetchMock;

    await renderWithProviders(React.createElement(ApprovalsInboxScreen));

    await waitFor(() => expect(screen.getByTestId('approval-rationale-req-1')).toBeTruthy());
    await fireEvent.changeText(screen.getByTestId('approval-rationale-req-1'), 'Looks safe');
    await fireEvent.press(screen.getByTestId('approval-approve-req-1'));

    await waitFor(() => expect(fetchMock).toHaveBeenCalledWith(expect.stringContaining('/decisions'), expect.objectContaining({ method: 'POST' })));
  });
});

describe('self-approval is rejected server-side, no separate client check (FR-011, CHK002)', () => {
  it('a 403 self_approval_rejected from the decide endpoint surfaces the same denial as Web', async () => {
    __setMockParams({ orgId: 'org-1', workspaceId: 'ws-1', projectId: 'proj-1' });
    global.fetch = jest.fn().mockImplementation((url: string, init?: RequestInit) => {
      if (init?.method === 'POST' && url.includes('/decisions')) {
        return jsonResponse({ error: { code: 'self_approval_rejected' } }, 403);
      }
      return jsonResponse([{ id: 'req-1', risk_class: 'EXTERNAL_WRITE', status: 'pending', initiating_actor_id: 'u1', created_at: '' }]);
    });

    await renderWithProviders(React.createElement(ApprovalsInboxScreen));

    await waitFor(() => expect(screen.getByTestId('approval-rationale-req-1')).toBeTruthy());
    await fireEvent.changeText(screen.getByTestId('approval-rationale-req-1'), 'Approving my own request');
    await fireEvent.press(screen.getByTestId('approval-approve-req-1'));

    await waitFor(() => expect(screen.getByTestId('approval-error-req-1')).toBeTruthy());
    expect(screen.getByText('You cannot decide a request you initiated yourself.')).toBeTruthy();
  });
});
