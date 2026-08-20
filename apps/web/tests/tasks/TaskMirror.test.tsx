import { screen } from '@testing-library/react';
import { Route, Routes } from 'react-router';
import { describe, expect, it } from 'vitest';
import { TaskDetail } from '../../src/features/tasks/TaskDetail';
import { renderWithProviders } from '../test-utils';

function mockFetch(mirror: unknown | null) {
  global.fetch = (async (input: RequestInfo | URL) => {
    const url = typeof input === 'string' ? input : input.toString();
    if (url === '/tasks/t1' ) {
      return new Response(JSON.stringify({
        id: 't1', project_id: 'p1', board_id: 'b1', column_id: 'c1', title: 'Linked task',
        description: null, priority: null, due_date: null, labels: [], task_type: 'TASK',
        idea_id: null, position: 'a', reporter_id: 'u1', assignee_ids: [],
        created_at: new Date(0).toISOString(), updated_at: new Date(0).toISOString(),
      }), { status: 200 });
    }
    if (url.endsWith('/integrations/github/mirror')) {
      return mirror === null
        ? new Response(null, { status: 404 })
        : new Response(JSON.stringify({ refs: mirror }), { status: 200 });
    }
    if (url.endsWith('/checklist')) return new Response(JSON.stringify({ items: [] }), { status: 200 });
    if (url.endsWith('/comments')) return new Response(JSON.stringify({ comments: [] }), { status: 200 });
    if (url.endsWith('/dependencies')) return new Response(JSON.stringify({ dependencies: [] }), { status: 200 });
    if (url.endsWith('/activity')) return new Response(JSON.stringify({ events: [] }), { status: 200 });
    if (url.endsWith('/integrations/github/issue')) return new Response(null, { status: 404 });
    return new Response(JSON.stringify({}), { status: 200 });
  }) as typeof fetch;
}

describe('TaskDetail GitHub mirror (feature 033)', () => {
  it('renders issue state, items and the diverged badge', async () => {
    mockFetch([{
      external_id: '42',
      external_url: 'https://github.com/o/r/issues/42',
      issue_state: 'closed',
      issue_state_updated_at: '2026-08-20T12:00:00Z',
      diverged: true,
      items: [
        { kind: 'pr', identifier: '9', url: 'https://github.com/o/r/pull/9', state: 'open' },
        { kind: 'commit', identifier: 'abc1234def', url: null, state: null },
      ],
    }]);
    renderWithProviders(<Routes><Route path="/tasks/:taskId" element={<TaskDetail />} /></Routes>, { route: '/tasks/t1' });

    expect(await screen.findByText('GitHub activity')).toBeTruthy();
    expect(screen.getByText('Closed')).toBeTruthy();
    expect(screen.getByText('Diverged')).toBeTruthy();
    expect(screen.getByRole('link', { name: '#9' }).getAttribute('href')).toBe('https://github.com/o/r/pull/9');
    expect(screen.getByText('abc1234')).toBeTruthy();
  });

  it('renders nothing when the task has no mirror', async () => {
    mockFetch(null);
    renderWithProviders(<Routes><Route path="/tasks/:taskId" element={<TaskDetail />} /></Routes>, { route: '/tasks/t1' });
    expect(await screen.findByRole('heading', { name: 'Linked task' })).toBeTruthy();
    expect(screen.queryByText('GitHub activity')).toBeNull();
  });
});
