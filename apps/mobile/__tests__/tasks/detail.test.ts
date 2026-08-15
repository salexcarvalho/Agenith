import { screen, waitFor } from '@testing-library/react-native';
import React from 'react';
import TaskDetailScreen from '../../app/(tabs)/organizations/[orgId]/workspaces/[workspaceId]/projects/[projectId]/boards/[boardId]/tasks/[taskId]';
import { __setMockParams } from '../../__mocks__/expo-router';
import { renderWithProviders } from '../testUtils/renderWithProviders';

jest.mock('expo-router');
jest.mock('expo-secure-store');

function jsonResponse(body: unknown) {
  return Promise.resolve(new Response(JSON.stringify(body), { status: 200 }));
}

describe('Task detail shows content/checklist/comments/dependencies (FR-006)', () => {
  it('renders title, description, checklist count, comments and dependency count', async () => {
    __setMockParams({ orgId: 'org-1', workspaceId: 'ws-1', projectId: 'proj-1', boardId: 'board-1', taskId: 'task-1' });
    global.fetch = jest.fn().mockImplementation((url: string) => {
      if (url.includes('/activity')) {
        return jsonResponse({
          events: [
            { type: 'checklist', actor_user_id: 'u1', timestamp: new Date(0).toISOString(), data: { item_id: 'i1', text: 'Write tests', completed: false } },
            { type: 'comment', actor_user_id: 'u2', timestamp: new Date(1).toISOString(), data: { comment_id: 'c1', body: 'Almost done' } },
            { type: 'dependency', actor_user_id: 'u1', timestamp: new Date(2).toISOString(), data: { blocking_task_id: 'task-1', blocked_task_id: 'task-2' } },
          ],
        });
      }
      return jsonResponse({
        id: 'task-1', project_id: 'proj-1', board_id: 'board-1', column_id: 'col-1', title: 'Ship feature',
        description: 'Full rollout', priority: 'high', due_date: null, labels: [], task_type: 'task', idea_id: null,
        position: 'm', reporter_id: 'u1', assignee_ids: [], created_at: '', updated_at: '',
      });
    });

    await renderWithProviders(React.createElement(TaskDetailScreen));

    await waitFor(() => expect(screen.getByTestId('task-title').props.children).toBe('Ship feature'));
    expect(screen.getByTestId('task-description').props.children).toBe('Full rollout');
    await waitFor(() => expect(screen.getByTestId('task-checklist-heading').props.children.join('')).toBe('Checklist (1)'));
    expect(screen.getByTestId('task-dependencies-heading').props.children.join('')).toBe('Dependencies (1)');
    expect(screen.getByText('Almost done')).toBeTruthy();
  });
});
