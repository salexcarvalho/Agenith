import { fireEvent, screen, waitFor } from '@testing-library/react-native';
import React from 'react';
import TaskDetailScreen from '../../app/(tabs)/organizations/[orgId]/workspaces/[workspaceId]/projects/[projectId]/boards/[boardId]/tasks/[taskId]';
import { __setMockParams } from '../../__mocks__/expo-router';
import { renderWithProviders } from '../testUtils/renderWithProviders';

jest.mock('expo-router');
jest.mock('expo-secure-store');

function jsonResponse(body: unknown, status = 200) {
  return Promise.resolve(new Response(JSON.stringify(body), { status }));
}

describe('Task edit submitted through the existing 007 API (FR-007)', () => {
  it('patches /tasks/{id} with the updated description', async () => {
    __setMockParams({ orgId: 'org-1', workspaceId: 'ws-1', projectId: 'proj-1', boardId: 'board-1', taskId: 'task-1' });
    const fetchMock = jest.fn().mockImplementation((url: string, init?: RequestInit) => {
      if (init?.method === 'PATCH') {
        expect(url).toContain('/tasks/task-1');
        const body = JSON.parse(init.body as string);
        expect(body.description).toBe('New details');
        return jsonResponse({ id: 'task-1', project_id: 'proj-1', board_id: 'board-1', column_id: 'col-1', title: 'T', description: 'New details', priority: null, due_date: null, labels: [], task_type: 'task', idea_id: null, position: 'm', reporter_id: 'u1', assignee_ids: [], created_at: '', updated_at: '' });
      }
      if (url.includes('/activity')) return jsonResponse({ events: [] });
      return jsonResponse({ id: 'task-1', project_id: 'proj-1', board_id: 'board-1', column_id: 'col-1', title: 'T', description: 'Original', priority: null, due_date: null, labels: [], task_type: 'task', idea_id: null, position: 'm', reporter_id: 'u1', assignee_ids: [], created_at: '', updated_at: '' });
    });
    global.fetch = fetchMock;

    await renderWithProviders(React.createElement(TaskDetailScreen));

    await waitFor(() => expect(screen.getByTestId('task-edit-toggle')).toBeTruthy());
    await fireEvent.press(screen.getByTestId('task-edit-toggle'));
    await fireEvent.changeText(screen.getByTestId('task-edit-description'), 'New details');
    await fireEvent.press(screen.getByTestId('task-edit-save'));

    await waitFor(() => expect(fetchMock).toHaveBeenCalledWith(expect.stringContaining('/tasks/task-1'), expect.objectContaining({ method: 'PATCH' })));
  });
});
