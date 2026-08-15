import { screen, waitFor } from '@testing-library/react-native';
import React from 'react';
import ActivitySummaryScreen from '../../app/(tabs)/organizations/[orgId]/workspaces/[workspaceId]/projects/[projectId]/activity/index';
import { __setMockParams } from '../../__mocks__/expo-router';
import { renderWithProviders } from '../testUtils/renderWithProviders';

jest.mock('expo-router');
jest.mock('expo-secure-store');

function jsonResponse(body: unknown) {
  return Promise.resolve(new Response(JSON.stringify(body), { status: 200 }));
}

describe('activity summary reflects recent Idea/Task/approval events (FR-012)', () => {
  it('merges Idea and Task activity into one chronological summary', async () => {
    __setMockParams({ orgId: 'org-1', workspaceId: 'ws-1', projectId: 'proj-1' });
    global.fetch = jest.fn().mockImplementation((url: string) => {
      if (url.includes('/ideas/idea-1/activity')) {
        return jsonResponse({ events: [{ type: 'created', actor_user_id: 'u1', timestamp: new Date(10).toISOString(), data: {} }] });
      }
      if (url.endsWith('/projects/proj-1/ideas')) {
        return jsonResponse({ ideas: [{ id: 'idea-1', title: 'Faster onboarding', state: 'DRAFT', tags: [], created_by: 'u1', created_at: '' }] });
      }
      if (url.endsWith('/projects/proj-1/boards')) {
        return jsonResponse({ boards: [{ id: 'board-1', name: 'Sprint', created_at: '' }] });
      }
      if (url.endsWith('/boards/board-1/tasks')) {
        return jsonResponse([{ id: 'task-1', project_id: 'proj-1', board_id: 'board-1', column_id: 'col-1', title: 'Ship feature', description: null, priority: null, due_date: null, labels: [], task_type: 'task', idea_id: null, position: 'm', reporter_id: 'u1', assignee_ids: [], created_at: '', updated_at: '' }]);
      }
      if (url.includes('/tasks/task-1/activity')) {
        return jsonResponse({ events: [{ type: 'created', actor_user_id: 'u1', timestamp: new Date(20).toISOString(), data: {} }] });
      }
      return jsonResponse({});
    });

    await renderWithProviders(React.createElement(ActivitySummaryScreen));

    await waitFor(() => expect(screen.getByText('Faster onboarding')).toBeTruthy());
    expect(screen.getByText('Ship feature')).toBeTruthy();
  });
});
