import { screen, waitFor } from '@testing-library/react-native';
import React from 'react';
import ApprovalsInboxScreen from '../../app/(tabs)/organizations/[orgId]/workspaces/[workspaceId]/projects/[projectId]/approvals/index';
import { __setMockParams } from '../../__mocks__/expo-router';
import { renderWithProviders } from '../testUtils/renderWithProviders';

jest.mock('expo-router');
jest.mock('expo-secure-store');

describe('inbox matches 013s existing API response for the account (FR-009)', () => {
  it('lists only pending requests, filtering out already-decided ones', async () => {
    __setMockParams({ orgId: 'org-1', workspaceId: 'ws-1', projectId: 'proj-1' });
    global.fetch = jest.fn().mockResolvedValue(
      new Response(
        JSON.stringify([
          { id: 'req-1', risk_class: 'EXTERNAL_WRITE', status: 'pending', initiating_actor_id: 'u2', created_at: '' },
          { id: 'req-2', risk_class: 'DESTRUCTIVE', status: 'approved', initiating_actor_id: 'u2', created_at: '' },
        ]),
        { status: 200 },
      ),
    );

    await renderWithProviders(React.createElement(ApprovalsInboxScreen));

    await waitFor(() => expect(screen.getByTestId('approval-row-req-1')).toBeTruthy());
    expect(screen.queryByTestId('approval-row-req-2')).toBeNull();
  });
});
