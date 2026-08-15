import { fireEvent, screen, waitFor } from '@testing-library/react-native';
import React from 'react';
import BoardScreen from '../../app/(tabs)/organizations/[orgId]/workspaces/[workspaceId]/projects/[projectId]/boards/[boardId]/index';
import { __setMockParams } from '../../__mocks__/expo-router';
import { renderWithProviders } from '../testUtils/renderWithProviders';

jest.mock('expo-router');
jest.mock('expo-secure-store');

function jsonResponse(body: unknown, status = 200) {
  return Promise.resolve(new Response(JSON.stringify(body), { status }));
}

const BOARD = { id: 'board-1', name: 'Sprint Board', columns: [{ id: 'col-1', name: 'Backlog', position: 'a', wip_limit: null }, { id: 'col-2', name: 'Doing', position: 'b', wip_limit: 1 }] };
const TASK = { id: 't1', project_id: 'proj-1', board_id: 'board-1', column_id: 'col-1', title: 'Write spec', description: null, priority: null, due_date: null, labels: [], task_type: 'task', idea_id: null, position: 'm', reporter_id: 'u1', assignee_ids: [], created_at: '', updated_at: '' };

describe('move via action-sheet picker → same atomic check-and-move result as Web (FR-008, SC-002, CHK001)', () => {
  it('moving a task calls POST /tasks/{id}/move with the target column', async () => {
    __setMockParams({ orgId: 'org-1', workspaceId: 'ws-1', projectId: 'proj-1', boardId: 'board-1' });
    const fetchMock = jest.fn().mockImplementation((url: string, init?: RequestInit) => {
      if (url.endsWith('/move')) {
        const body = JSON.parse(init!.body as string);
        expect(body.column_id).toBe('col-2');
        return jsonResponse({ id: 't1', column_id: 'col-2', position: body.position });
      }
      if (url.endsWith('/tasks')) return jsonResponse([TASK]);
      return jsonResponse(BOARD);
    });
    global.fetch = fetchMock;

    await renderWithProviders(React.createElement(BoardScreen));

    await waitFor(() => expect(screen.getByTestId('task-move-t1')).toBeTruthy());
    await fireEvent.press(screen.getByTestId('task-move-t1'));
    await fireEvent.press(screen.getByTestId('move-target-col-2'));

    await waitFor(() => expect(fetchMock).toHaveBeenCalledWith(expect.stringContaining('/tasks/t1/move'), expect.objectContaining({ method: 'POST' })));
  });

  it('a move exceeding the WIP limit shows a clear rejection, not a silent allow (FR-008 scenario 5)', async () => {
    __setMockParams({ orgId: 'org-1', workspaceId: 'ws-1', projectId: 'proj-1', boardId: 'board-1' });
    global.fetch = jest.fn().mockImplementation((url: string) => {
      if (url.endsWith('/move')) {
        return jsonResponse({ error: { code: 'wip_limit_exceeded', limit: 1 } }, 409);
      }
      if (url.endsWith('/tasks')) return jsonResponse([TASK]);
      return jsonResponse(BOARD);
    });

    await renderWithProviders(React.createElement(BoardScreen));

    await waitFor(() => expect(screen.getByTestId('task-move-t1')).toBeTruthy());
    await fireEvent.press(screen.getByTestId('task-move-t1'));
    await fireEvent.press(screen.getByTestId('move-target-col-2'));

    await waitFor(() => expect(screen.getByTestId('move-error')).toBeTruthy());
    expect(screen.getByText('This column is at its WIP limit.')).toBeTruthy();
  });
});
