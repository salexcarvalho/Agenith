import { screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Route, Routes } from 'react-router';
import { describe, expect, it } from 'vitest';
import { TaskDetail } from '../../src/features/tasks/TaskDetail';
import { renderWithProviders } from '../test-utils';

function mockTaskWithComments(comments: Array<Record<string, unknown>>) {
  global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input.toString();
    const method = init?.method ?? 'GET';
    const body = init?.body ? JSON.parse(init.body as string) : {};

    if (url === '/users/me') return new Response(JSON.stringify({ id: 'u1', email: 'a@example.com', display_name: null, avatar_url: null }), { status: 200 });
    if (url === '/tasks/t1' && method === 'GET') return new Response(JSON.stringify({ id: 't1', project_id: 'p1', board_id: 'b1', column_id: 'c1', title: 'T', description: null, priority: null, due_date: null, labels: [], task_type: 'TASK', idea_id: null, position: 'a', reporter_id: 'u1', assignee_ids: [], created_at: new Date(0).toISOString(), updated_at: new Date(0).toISOString() }), { status: 200 });
    if (url.endsWith('/checklist')) return new Response(JSON.stringify({ items: [] }), { status: 200 });
    if (url === '/tasks/t1/comments' && method === 'GET') return new Response(JSON.stringify({ comments }), { status: 200 });
    if (url.startsWith('/tasks/t1/comments/') && method === 'PATCH') {
      const target = comments.find((c) => c.id === url.split('/').pop());
      if (target) target.body = body.body;
      return new Response(JSON.stringify(target), { status: 200 });
    }
    if (url.startsWith('/tasks/t1/comments/') && method === 'DELETE') {
      const idx = comments.findIndex((c) => c.id === url.split('/').pop());
      if (idx >= 0) comments.splice(idx, 1);
      return new Response(JSON.stringify({ status: 'deleted' }), { status: 200 });
    }
    if (url.endsWith('/dependencies')) return new Response(JSON.stringify({ dependencies: [] }), { status: 200 });
    if (url.endsWith('/activity')) return new Response(JSON.stringify({ events: [] }), { status: 200 });
    if (url.endsWith('/integrations/github/issue')) return new Response(null, { status: 404 });
    return new Response(JSON.stringify({}), { status: 200 });
  }) as typeof fetch;
}

describe('TaskDetail comment author gating (feature 026)', () => {
  it('shows edit/delete controls only on the current user\'s own comment', async () => {
    mockTaskWithComments([
      { id: 'own', task_id: 't1', author_user_id: 'u1', body: 'Mine', created_at: new Date(0).toISOString(), edited_at: null, deleted_at: null },
      { id: 'other', task_id: 't1', author_user_id: 'u2', body: 'Not mine', created_at: new Date(0).toISOString(), edited_at: null, deleted_at: null },
    ]);
    renderWithProviders(<Routes><Route path="/tasks/:taskId" element={<TaskDetail />} /></Routes>, { route: '/tasks/t1' });

    await screen.findByText('Mine');
    await screen.findByText('Not mine');

    const editButtons = await screen.findAllByRole('button', { name: 'Edit' });
    expect(editButtons).toHaveLength(1);
  });

  it('lets the author edit their own comment', async () => {
    const comments = [
      { id: 'own', task_id: 't1', author_user_id: 'u1', body: 'Mine', created_at: new Date(0).toISOString(), edited_at: null, deleted_at: null },
    ];
    mockTaskWithComments(comments);
    const user = userEvent.setup();
    renderWithProviders(<Routes><Route path="/tasks/:taskId" element={<TaskDetail />} /></Routes>, { route: '/tasks/t1' });

    await screen.findByText('Mine');
    await user.click(await screen.findByRole('button', { name: 'Edit' }));
    const textarea = screen.getByLabelText('Edit comment');
    await user.clear(textarea);
    await user.type(textarea, 'Edited body');
    const dialog = screen.getByRole('dialog');
    await user.click(within(dialog).getByRole('button', { name: 'Save' }));

    await waitFor(() => expect(screen.getByText('Edited body')).toBeTruthy());
  });
});
