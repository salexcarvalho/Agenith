import { screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { TasksList } from '../../src/features/tasks/TasksList';
import { renderWithProviders } from '../test-utils';
import { mockBoardsFetch } from '../boards/mockBoardsFetch';

describe('TasksList aggregates tasks across a project\'s boards (feature 023 — no project-wide endpoint exists)', () => {
  it('shows tasks from every board, labeled with their board name', async () => {
    const state = mockBoardsFetch();
    state.boards.push(
      { id: 'b1', name: 'Sprint Board', created_at: new Date(0).toISOString() },
      { id: 'b2', name: 'Backlog', created_at: new Date(0).toISOString() },
    );
    const makeTask = (id: string, boardId: string, title: string) => ({
      id, project_id: 'p1', board_id: boardId, column_id: 'col-1', title, description: null,
      priority: null, due_date: null, labels: [], task_type: 'TASK', idea_id: null, position: 'a',
      reporter_id: 'u1', assignee_ids: [], created_at: new Date(0).toISOString(), updated_at: new Date(0).toISOString(),
    });
    state.tasksByBoard.b1 = [makeTask('t1', 'b1', 'Write tests')];
    state.tasksByBoard.b2 = [makeTask('t2', 'b2', 'Plan sprint')];

    renderWithProviders(<TasksList />);

    expect(await screen.findByText('Write tests')).toBeTruthy();
    expect(screen.getByText('Plan sprint')).toBeTruthy();
    expect(screen.getByText('Sprint Board')).toBeTruthy();
    expect(screen.getByText('Backlog')).toBeTruthy();
  });

  it('shows an empty state when the project has no boards or tasks', async () => {
    mockBoardsFetch();
    renderWithProviders(<TasksList />);
    expect(await screen.findByText('No tasks yet.')).toBeTruthy();
  });
});
