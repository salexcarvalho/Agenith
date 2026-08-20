import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Route, Routes } from 'react-router';
import { describe, expect, it } from 'vitest';
import { TaskDetail } from '../../src/features/tasks/TaskDetail';
import { renderWithProviders } from '../test-utils';

function mockFetch(onPatch: (body: Record<string, unknown>) => Response) {
  const task = {
    id: 't1', project_id: 'p1', board_id: 'b1', column_id: 'c1', title: 'Scheduled task',
    description: null, priority: null, due_date: '2026-09-10', labels: [], task_type: 'TASK',
    idea_id: null, position: 'a', reporter_id: 'u1', assignee_ids: [],
    created_at: new Date(0).toISOString(), updated_at: new Date(0).toISOString(),
    start_date: '2026-09-01', estimate_days: 3.5, milestone: true, progress: 40,
  };
  global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input.toString();
    const method = init?.method ?? 'GET';
    if (url === '/tasks/t1' && method === 'GET') return new Response(JSON.stringify(task), { status: 200 });
    if (url === '/tasks/t1' && method === 'PATCH') return onPatch(JSON.parse(init?.body as string));
    if (url.endsWith('/checklist')) return new Response(JSON.stringify({ items: [] }), { status: 200 });
    if (url.endsWith('/comments')) return new Response(JSON.stringify({ comments: [] }), { status: 200 });
    if (url.endsWith('/dependencies')) return new Response(JSON.stringify({ dependencies: [] }), { status: 200 });
    if (url.endsWith('/activity')) return new Response(JSON.stringify({ events: [] }), { status: 200 });
    if (url.endsWith('/integrations/github/issue') || url.endsWith('/integrations/github/mirror')) {
      return new Response(null, { status: 404 });
    }
    return new Response(JSON.stringify({}), { status: 200 });
  }) as typeof fetch;
}

describe('TaskDetail schedule (feature 034)', () => {
  it('loads schedule fields and submits the patch', async () => {
    const patches: Record<string, unknown>[] = [];
    mockFetch((body) => { patches.push(body); return new Response(JSON.stringify({}), { status: 200 }); });
    renderWithProviders(<Routes><Route path="/tasks/:taskId" element={<TaskDetail />} /></Routes>, { route: '/tasks/t1' });
    const user = userEvent.setup();

    expect(await screen.findByText('Schedule')).toBeTruthy();
    expect((screen.getByLabelText('Start date') as HTMLInputElement).value).toBe('2026-09-01');
    expect((screen.getByLabelText('Progress (%)') as HTMLInputElement).value).toBe('40');

    await user.clear(screen.getByLabelText('Progress (%)'));
    await user.type(screen.getByLabelText('Progress (%)'), '60');
    await user.click(screen.getByRole('button', { name: 'Save schedule' }));

    await waitFor(() => expect(patches).toHaveLength(1));
    expect(patches[0]).toMatchObject({
      start_date: '2026-09-01', due_date: '2026-09-10', estimate_days: 3.5,
      milestone: true, progress: 60,
    });
  });

  it('shows the schedule error on 400 invalid_schedule', async () => {
    mockFetch(() => new Response(JSON.stringify({ detail: { error: { code: 'invalid_schedule' } } }), { status: 400 }));
    renderWithProviders(<Routes><Route path="/tasks/:taskId" element={<TaskDetail />} /></Routes>, { route: '/tasks/t1' });
    const user = userEvent.setup();

    await screen.findByText('Schedule');
    await user.click(screen.getByRole('button', { name: 'Save schedule' }));
    expect(await screen.findByRole('alert')).toBeTruthy();
  });
});
