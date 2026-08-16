import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import React from 'react';
import { Route, Routes } from 'react-router';
import { describe, expect, it } from 'vitest';
import { BoardDetail } from '../../src/features/boards/BoardDetail';
import { renderWithProviders } from '../test-utils';
import { mockBoardsFetch } from './mockBoardsFetch';

function renderBoardDetail() {
  return renderWithProviders(
    React.createElement(Routes, null, React.createElement(Route, { path: '/boards/:boardId', element: <BoardDetail /> })),
    { route: '/boards/b1' },
  );
}

describe('BoardDetail (feature 023)', () => {
  it('renders columns and tasks, and moving a task calls POST /tasks/{id}/move', async () => {
    const state = mockBoardsFetch();
    state.boardsById.b1 = {
      id: 'b1',
      name: 'Sprint Board',
      columns: [
        { id: 'col-todo', name: 'To do', position: 'a', wip_limit: null },
        { id: 'col-done', name: 'Done', position: 'b', wip_limit: null },
      ],
    };
    state.tasksByBoard.b1 = [
      {
        id: 't1', project_id: 'p1', board_id: 'b1', column_id: 'col-todo', title: 'Write tests',
        description: null, priority: null, due_date: null, labels: [], task_type: 'TASK', idea_id: null,
        position: 'a', reporter_id: 'u1', assignee_ids: [], created_at: new Date(0).toISOString(),
        updated_at: new Date(0).toISOString(),
      },
    ];

    renderBoardDetail();

    expect(await screen.findByText('Sprint Board')).toBeTruthy();
    expect(screen.getByText('Write tests')).toBeTruthy();

    const user = userEvent.setup();
    await user.selectOptions(screen.getByLabelText('Move to column'), 'col-done');

    await waitFor(() => {
      expect(state.tasksByBoard.b1[0].column_id).toBe('col-done');
    });
  });

  it('adds a column and creates a task through the existing API contracts', async () => {
    const state = mockBoardsFetch();
    state.boardsById.b1 = { id: 'b1', name: 'Delivery', columns: [] };
    state.tasksByBoard.b1 = [];
    renderBoardDetail();
    const user = userEvent.setup();

    await user.type(await screen.findByLabelText('Column name'), 'Backlog');
    await user.click(screen.getByRole('button', { name: 'Add column' }));
    expect(await screen.findByRole('heading', { name: 'Backlog' })).toBeTruthy();

    await user.type(screen.getByLabelText('Task title'), 'First task');
    await user.click(screen.getByRole('button', { name: 'Create task' }));
    expect(await screen.findByText('First task')).toBeTruthy();
    expect(state.tasksByBoard.b1).toHaveLength(1);

    await user.clear(screen.getByLabelText('Column name: Backlog'));
    await user.type(screen.getByLabelText('Column name: Backlog'), 'In progress');
    await user.type(screen.getByLabelText('WIP limit: Backlog'), '2');
    await user.click(screen.getByRole('button', { name: 'Save column' }));
    expect(await screen.findByRole('heading', { name: 'In progress' })).toBeTruthy();
    expect(state.boardsById.b1.columns[0].wip_limit).toBe(2);
  });
});
