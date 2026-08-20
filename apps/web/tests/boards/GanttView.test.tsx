import { screen } from '@testing-library/react';
import React from 'react';
import { Route, Routes } from 'react-router';
import { describe, expect, it } from 'vitest';
import { GanttView } from '../../src/features/boards/GanttView';
import { renderWithProviders } from '../test-utils';

function mockFetch(tasks: unknown[], edges: unknown[] = []) {
  global.fetch = (async (input: RequestInfo | URL) => {
    const url = typeof input === 'string' ? input : input.toString();
    if (url.endsWith('/boards/b1')) {
      return new Response(JSON.stringify({ id: 'b1', name: 'Sprint', columns: [{ id: 'c1', name: 'To do', position: 'a', wip_limit: null }] }), { status: 200 });
    }
    if (url.endsWith('/boards/b1/tasks')) return new Response(JSON.stringify(tasks), { status: 200 });
    if (url.endsWith('/boards/b1/dependencies')) return new Response(JSON.stringify({ edges }), { status: 200 });
    return new Response(JSON.stringify({}), { status: 200 });
  }) as typeof fetch;
}

const base = {
  project_id: 'p1', board_id: 'b1', column_id: 'c1', description: null, priority: null,
  labels: [], task_type: 'TASK', idea_id: null, position: 'a', reporter_id: 'u1',
  assignee_ids: [], created_at: '', updated_at: '',
};

function render() {
  return renderWithProviders(
    React.createElement(Routes, null, React.createElement(Route, { path: '/boards/:boardId/gantt', element: <GanttView /> })),
    { route: '/boards/b1/gantt' },
  );
}

describe('GanttView (feature 035)', () => {
  it('renders bar with progress, milestone diamond and unscheduled section', async () => {
    mockFetch([
      { ...base, id: 't1', title: 'Barred', start_date: '2026-09-01', due_date: '2026-09-05', progress: 40, milestone: false, position: 'a' },
      { ...base, id: 't2', title: 'Mark', start_date: '2026-09-03', due_date: '2026-09-03', progress: 0, milestone: true, position: 'b' },
      { ...base, id: 't3', title: 'Loose', due_date: null, start_date: null, progress: 0, milestone: false, position: 'c' },
    ]);
    render();

    expect(await screen.findByText('Gantt: Sprint')).toBeTruthy();
    const bar = screen.getByTestId('gantt-bar-t1');
    expect(bar.getAttribute('style')).toContain('grid-column');
    expect(screen.getByLabelText('Progress (%): 40')).toBeTruthy();
    expect(screen.getByLabelText('Milestone: Mark').textContent).toBe('◆');
    expect(screen.getByText('Unscheduled')).toBeTruthy();
    expect(screen.getByRole('link', { name: 'Loose' })).toBeTruthy();
  });

  it('shows dependency indicators with titles', async () => {
    mockFetch(
      [
        { ...base, id: 't1', title: 'First', start_date: '2026-09-01', due_date: '2026-09-02', progress: 0, milestone: false, position: 'a' },
        { ...base, id: 't2', title: 'Second', start_date: '2026-09-03', due_date: '2026-09-04', progress: 0, milestone: false, position: 'b' },
      ],
      [{ blocking_task_id: 't1', blocked_task_id: 't2' }],
    );
    render();
    expect(await screen.findByText(/Blocked by: First/)).toBeTruthy();
    expect(screen.getByText(/Blocks: Second/)).toBeTruthy();
  });

  it('renders the empty state when nothing is scheduled', async () => {
    mockFetch([{ ...base, id: 't3', title: 'Loose', start_date: null, due_date: null, progress: 0, milestone: false }]);
    render();
    expect(await screen.findByText(/No scheduled tasks yet/)).toBeTruthy();
  });
});
