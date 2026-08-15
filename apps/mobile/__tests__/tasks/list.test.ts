import { screen, waitFor } from '@testing-library/react-native';
import React from 'react';
import BoardScreen from '../../app/(tabs)/organizations/[orgId]/workspaces/[workspaceId]/projects/[projectId]/boards/[boardId]/index';
import { __setMockParams } from '../../__mocks__/expo-router';
import { renderWithProviders } from '../testUtils/renderWithProviders';

jest.mock('expo-router');
jest.mock('expo-secure-store');

function jsonResponse(body: unknown) {
  return Promise.resolve(new Response(JSON.stringify(body), { status: 200 }));
}

describe('Board Task/column view matches Web (FR-005)', () => {
  it('renders exactly the columns and tasks the API returns', async () => {
    __setMockParams({ orgId: 'org-1', workspaceId: 'ws-1', projectId: 'proj-1', boardId: 'board-1' });
    global.fetch = jest.fn().mockImplementation((url: string) => {
      if (url.endsWith('/tasks')) {
        return jsonResponse([
          { id: 't1', project_id: 'proj-1', board_id: 'board-1', column_id: 'col-1', title: 'Write spec', description: null, priority: null, due_date: null, labels: [], task_type: 'task', idea_id: null, position: 'm', reporter_id: 'u1', assignee_ids: [], created_at: '', updated_at: '' },
        ]);
      }
      return jsonResponse({ id: 'board-1', name: 'Sprint Board', columns: [{ id: 'col-1', name: 'Backlog', position: 'a', wip_limit: null }] });
    });

    await renderWithProviders(React.createElement(BoardScreen));

    await waitFor(() => expect(screen.getByText('Backlog')).toBeTruthy());
    expect(screen.getByText('Write spec')).toBeTruthy();
  });
});
