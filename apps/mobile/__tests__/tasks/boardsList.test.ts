import { screen, waitFor } from '@testing-library/react-native';
import React from 'react';
import BoardsListScreen from '../../app/(tabs)/organizations/[orgId]/workspaces/[workspaceId]/projects/[projectId]/boards/index';
import { __setMockParams } from '../../__mocks__/expo-router';
import { renderWithProviders } from '../testUtils/renderWithProviders';

jest.mock('expo-router');
jest.mock('expo-secure-store');

describe('Boards list screen', () => {
  it('lists the Project\'s Boards', async () => {
    __setMockParams({ orgId: 'org-1', workspaceId: 'ws-1', projectId: 'proj-1' });
    global.fetch = jest.fn().mockResolvedValue(
      new Response(JSON.stringify({ boards: [{ id: 'board-1', name: 'Sprint Board', created_at: '' }] }), { status: 200 }),
    );

    await renderWithProviders(React.createElement(BoardsListScreen));

    await waitFor(() => expect(screen.getByText('Sprint Board')).toBeTruthy());
  });
});
