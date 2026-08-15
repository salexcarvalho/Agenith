import { screen, waitFor } from '@testing-library/react-native';
import React from 'react';
import ApprovalRequestDetailScreen from '../../app/(tabs)/organizations/[orgId]/workspaces/[workspaceId]/projects/[projectId]/approvals/[requestId]';
import { __setMockParams } from '../../__mocks__/expo-router';
import { renderWithProviders } from '../testUtils/renderWithProviders';

jest.mock('expo-router');
jest.mock('expo-secure-store');

describe('a decided requests outcome/rationale remain visible (User Story 3 scenario 4)', () => {
  it('renders the recorded decision and rationale after the request is resolved', async () => {
    __setMockParams({ orgId: 'org-1', workspaceId: 'ws-1', projectId: 'proj-1', requestId: 'req-1' });
    global.fetch = jest.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          id: 'req-1', risk_class: 'EXTERNAL_WRITE', action_context: {}, initiating_actor_id: 'u2', status: 'approved',
          decisions: [{ approver_id: 'u1', decision: 'approve', rationale: 'Reviewed and safe', created_at: '' }],
        }),
        { status: 200 },
      ),
    );

    await renderWithProviders(React.createElement(ApprovalRequestDetailScreen));

    await waitFor(() => expect(screen.getByTestId('approval-status').props.children).toBe('approved'));
    expect(screen.getByTestId('approval-decision-outcome').props.children).toBe('approve');
    expect(screen.getByTestId('approval-decision-rationale').props.children).toBe('Reviewed and safe');
  });
});
