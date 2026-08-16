import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Route, Routes } from 'react-router';
import { describe, expect, it } from 'vitest';
import { TaskDetail } from '../../src/features/tasks/TaskDetail';
import { renderWithProviders } from '../test-utils';

describe('TaskDetail', () => {
  it('loads and mutates details, checklist, comments and dependencies', async () => {
    const state = { title: 'Initial task', checklist: [] as Array<Record<string, unknown>>, comments: [] as Array<Record<string, unknown>>, dependencies: [] as Array<Record<string, unknown>> };
    global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = typeof input === 'string' ? input : input.toString();
      const method = init?.method ?? 'GET';
      const body = init?.body ? JSON.parse(init.body as string) : {};
      if (url === '/tasks/t1' && method === 'GET') return new Response(JSON.stringify({ id: 't1', project_id: 'p1', board_id: 'b1', column_id: 'c1', title: state.title, description: null, priority: null, due_date: null, labels: [], task_type: 'TASK', idea_id: null, position: 'a', reporter_id: 'u1', assignee_ids: [], created_at: new Date(0).toISOString(), updated_at: new Date(0).toISOString() }), { status: 200 });
      if (url === '/tasks/t1' && method === 'PATCH') { state.title = body.title; return new Response(JSON.stringify({ ...body, id: 't1' }), { status: 200 }); }
      if (url.endsWith('/checklist') && method === 'GET') return new Response(JSON.stringify({ items: state.checklist }), { status: 200 });
      if (url.endsWith('/checklist') && method === 'POST') { state.checklist.push({ id: 'i1', text: body.text, completed: false, position: 'a' }); return new Response(JSON.stringify(state.checklist[0]), { status: 201 }); }
      if (url.endsWith('/comments') && method === 'GET') return new Response(JSON.stringify({ comments: state.comments }), { status: 200 });
      if (url.endsWith('/comments') && method === 'POST') { state.comments.push({ id: 'm1', task_id: 't1', author_user_id: 'u1', body: body.body, created_at: new Date(0).toISOString(), edited_at: null, deleted_at: null }); return new Response(JSON.stringify(state.comments[0]), { status: 201 }); }
      if (url.endsWith('/dependencies') && method === 'GET') return new Response(JSON.stringify({ dependencies: state.dependencies }), { status: 200 });
      if (url.endsWith('/dependencies') && method === 'POST') { state.dependencies.push({ id: 'd1', blocking_task_id: 't1', blocked_task_id: body.blocked_task_id }); return new Response(JSON.stringify(state.dependencies[0]), { status: 201 }); }
      if (url.endsWith('/activity')) return new Response(JSON.stringify({ events: [] }), { status: 200 });
      if (url.endsWith('/integrations/github/issue') && method === 'GET') return new Response(null, { status: 404 });
      return new Response(JSON.stringify({}), { status: 200 });
    }) as typeof fetch;

    renderWithProviders(<Routes><Route path="/tasks/:taskId" element={<TaskDetail />} /></Routes>, { route: '/tasks/t1' });
    const user = userEvent.setup();
    expect(await screen.findByRole('heading', { name: 'Initial task' })).toBeTruthy();
    await user.clear(screen.getByLabelText('Task title')); await user.type(screen.getByLabelText('Task title'), 'Updated task'); await user.click(screen.getByRole('button', { name: 'Save' }));
    expect(await screen.findByRole('heading', { name: 'Updated task' })).toBeTruthy();
    await user.type(screen.getByLabelText('New checklist item'), 'Verify'); await user.click(screen.getByRole('button', { name: 'Add item' })); expect(await screen.findByText('Verify')).toBeTruthy();
    await user.type(screen.getByLabelText('New comment'), 'Context'); await user.click(screen.getByRole('button', { name: 'Add comment' })); expect(await screen.findByText('Context')).toBeTruthy();
    await user.type(screen.getByLabelText('Blocked task ID'), '00000000-0000-0000-0000-000000000002'); await user.click(screen.getByRole('button', { name: 'Add dependency' })); expect(state.dependencies).toHaveLength(1);
  });
});
